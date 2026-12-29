"""Offline V3 tests. No real device, weights, or network are required."""

import io
import os
import subprocess
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

import citation_device as probe
import citation_infra as v2
import citation_infra_v3 as v3
import httpx
from behavior.design import Stop, digest, encode
from citation_setup import environment, record, resources
from test_track_a_behavior import Script

from fedrag import kaggle as kg

UID = "GPU-11111111-1111-1111-1111-111111111111"
OTHER = UID.replace("1", "2")
ROW = f"{UID}, Tesla T4, 7.5, 14500, 500, 15360, 0".encode()


class Native:
    def __init__(self):
        self.ends = 0

    def nvmlInit_v2(self):
        return 0

    def nvmlShutdown(self):
        self.ends += 1
        return 0

    def nvmlDeviceGetHandleByIndex_v2(self, index, ptr):
        if index != 0:
            raise AssertionError
        ptr._obj.value = 1
        return 0

    def nvmlDeviceGetUUID(self, handle, buf, size):
        buf.value = UID.encode()
        return 0

    def nvmlDeviceGetName(self, handle, buf, size):
        buf.value = b"Tesla T4"
        return 0

    def nvmlDeviceGetCudaComputeCapability(self, handle, major, minor):
        major._obj.value, minor._obj.value = 7, 5
        return 0

    def nvmlDeviceGetMemoryInfo(self, handle, ptr):
        ptr._obj.total = 15360 << 20
        ptr._obj.free = 14500 << 20
        ptr._obj.used = 500 << 20
        return 0

    def cuDriverGetVersion(self, ptr):
        ptr._obj.value = 12080
        return 0


class TestGPU(unittest.TestCase):
    def test_host_partial_identity_is_binding(self):
        self.output.return_value = ROW.replace(UID.encode(), OTHER.encode()).replace(
            b" 500,", b" bad,"
        )
        with self.assertRaisesRegex(probe.DiscoveryError, "gpu_identity"):
            probe.Device(None).read()
        self.assertEqual(self.native.ends, 1)

    def test_host_denials_are_terminal(self):
        for bad in (
            ROW.replace(b"T4", b"A100"),
            ROW.replace(b"7.5", b"8.0"),
            ROW.replace(b"14500", b"7167"),
        ):
            self.output.return_value = bad
            with self.assertRaises(probe.DiscoveryError):
                probe.Device(None).read()
        self.loader.assert_not_called()

    def test_native_identity_change(self):
        self.binary.return_value = None
        ex = self.experiment()
        ex.check(self.folder, "readiness")

        def changed(handle, buf, size):
            buf.value = OTHER.encode()
            return 0

        with (
            patch.object(self.native, "nvmlDeviceGetUUID", changed),
            self.assertRaisesRegex(Stop, "gpu_identity"),
        ):
            ex.check(self.folder, "acquisition", UID)
        self.assertEqual(record.verify(self.archive)["calls"]["unused"], 88)
        self.download.assert_not_called()

    def test_trusted_canonical_driver_mounts_only(self):
        for target in (
            "/usr/lib64-nvidia",
            "/usr/lib64-nvidia-extra",
            "/usr/lib/stubs",
            "/tmp/lib",
        ):

            def resolve(path, strict):
                return Path(target) if str(path) == "/usr/local/nvidia/lib64" else path

            with patch.object(Path, "resolve", resolve):
                env = probe.system_paths(lambda name: name in ("/usr/bin", target))
                self.assertEqual(
                    env.get("LD_LIBRARY_PATH"),
                    target if target == "/usr/lib64-nvidia" else None,
                )

    def test_offload_memory_and_private_subprocess(self):
        with patch.dict(os.environ, FEDRAG_SESSION_KEY="sentinel"):
            kg.gpu()
            self.output.return_value = ROW.replace(b"14500, 500", b"6500, 8500")
            self.assertEqual(kg.gpu(UID)["used_mib"], 8500)
            self.assertLessEqual(
                set(self.output.call_args.kwargs["env"]),
                {"PATH", "LD_LIBRARY_PATH", "CUDA_VISIBLE_DEVICES"},
            )
            with self.assertRaisesRegex(Stop, "vram"):
                resources.check(self.folder, {})

    def test_monitor_failure_prevents_finish(self):
        ex = self.experiment()
        self.output.side_effect = FileNotFoundError()
        self.loader.side_effect = OSError()
        with self.assertRaises(kg.Blocked):
            kg.gpu(UID)
        with self.assertRaisesRegex(Stop, "identity"):
            ex.finish()

    def test_malformed_counter_cannot_hide_denial(self):
        for old, new, code in (
            (UID.encode(), OTHER.encode(), "gpu_identity"),
            (b"T4", b"A100", "gpu_type"),
            (b"7.5", b"8.0", "gpu_compute"),
            (b"14500", b"7167", "vram"),
        ):
            self.output.return_value = ROW.replace(old, new).replace(b" 500,", b" bad,")
            with self.subTest(code=code), self.assertRaisesRegex(Stop, code):
                resources.check(self.folder, {})
        self.loader.assert_not_called()

    def test_strict_telemetry(self):
        for bad in (b"7_168", b"+7168", b"9999999999999", b"-1"):
            self.output.return_value = ROW.replace(b"14500", bad)
            with self.assertRaisesRegex(probe.DiscoveryError, "format"):
                probe.smi()
        self.output.return_value = ROW[:-1] + b"oops"
        with self.assertRaisesRegex(probe.DiscoveryError, "format"):
            probe.smi()

    def test_monitor_identity_loss_blocks_next_phase(self):
        ex = self.experiment()
        ex.check(self.folder, "readiness")
        ex.check(self.folder, "acquisition", UID)
        self.output.return_value = ROW.replace(UID.encode(), OTHER.encode())
        # The historical background sampler catches Blocked and carries on.
        with self.assertRaises(kg.Blocked):
            kg.gpu(UID)
        self.output.return_value = ROW
        with self.assertRaisesRegex(Stop, "identity"):
            ex.advance("preflight", True)
        self.assertEqual(record.verify(self.archive)["calls"]["unused"], 88)

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        enter = stack.enter_context
        self.folder = Path(enter(tempfile.TemporaryDirectory()))
        self.archive = self.folder / "synthetic.zip"
        enter(patch.dict(os.environ, CUDA_VISIBLE_DEVICES="0", CF_GPU_UUID=UID))
        self.binary = enter(patch("shutil.which", return_value="/usr/bin/nvidia-smi"))
        self.output = enter(patch("subprocess.check_output", return_value=ROW))
        self.native = Native()
        self.loader = enter(patch("ctypes.CDLL", return_value=self.native))
        enter(patch.object(kg, "available", return_value=10 * kg.GIB))
        enter(patch("os.sched_getaffinity", return_value={0}))
        enter(patch.object(resources, "cpu_quota", return_value=None))
        enter(
            patch(
                "shutil.disk_usage",
                return_value=SimpleNamespace(free=12 * kg.GIB, total=32 * kg.GIB),
            )
        )
        self.download = enter(
            patch("urllib.request.urlopen", side_effect=AssertionError)
        )
        enter(v3.configured())

    def experiment(self):
        return v2.Infrastructure(
            self.archive, "1" * 32, 0, scripted=True, clock=lambda: 1
        )

    def test_targeted_same_device_and_monitor(self):
        ex = self.experiment()
        self.assertEqual(ex.check(self.folder, "readiness"), UID)
        self.assertEqual(ex.check(self.folder, "acquisition", UID), UID)
        self.assertEqual(kg.resources(self.folder, device=UID)["gpu"]["used_mib"], 500)
        self.assertEqual(kg.gpu(UID)["uuid"], UID)
        for call in self.output.call_args_list:
            self.assertEqual(call.args[0][1:3], ["-i", "0"])
        with self.assertRaises(kg.Blocked):
            kg.gpu(OTHER)
        self.download.assert_not_called()

    def test_native_when_command_unavailable(self):
        self.binary.return_value = None
        ex = self.experiment()
        self.assertEqual(ex.check(self.folder, "readiness"), UID)
        self.binary.return_value = "/usr/bin/nvidia-smi"
        self.assertEqual(ex.check(self.folder, "acquisition", UID), UID)
        self.assertEqual(
            kg.resources(self.folder, device=UID)["gpu"]["free_mib"], 14500
        )
        self.output.assert_not_called()
        self.assertEqual(self.native.ends, 3)

    def test_command_errors_and_malformed_rows(self):
        for value in (
            b"",
            ROW + b"\n" + ROW,
            b"unexpected",
            ROW.replace(b"14500", b"N/A"),
            subprocess.CalledProcessError(2, "sentinel"),
            subprocess.TimeoutExpired("sentinel", 8),
            FileNotFoundError("sentinel"),
        ):
            with self.subTest(value=value):
                self.output.side_effect = [value]
                self.assertEqual(probe.Device(UID).read()["used_mib"], 500)

    def test_no_fallback_on_device_or_resource_denial(self):
        for wrong, code in (
            (ROW.replace(UID.encode(), OTHER.encode()), "gpu_identity"),
            (ROW.replace(b"T4", b"A100"), "gpu_type"),
            (ROW.replace(b"7.5", b"8.0"), "gpu_compute"),
            (ROW.replace(b"14500", b"7167"), "vram"),
        ):
            self.output.return_value = wrong
            with self.subTest(code=code), self.assertRaisesRegex(Stop, code):
                resources.check(self.folder, {})
        self.loader.assert_not_called()
        self.download.assert_not_called()

    def test_failed_discovery_has_verified_bounded_receipt(self):
        self.binary.return_value = None
        self.loader.side_effect = OSError("sensitive-sentinel")
        ex = self.experiment()
        with self.assertRaisesRegex(Stop, "smi_missing_nvml_load"):
            ex.check(self.folder, "readiness")
        result = record.verify(self.archive, allow_original=False)
        self.assertEqual(result["stop"], "smi_missing_nvml_load")
        self.assertEqual(result["calls"]["unused"], 88)
        with ZipFile(self.archive) as z:
            raw = b"".join(z.read(name) for name in z.namelist())
        self.assertNotIn(UID.encode(), raw)
        self.assertNotIn(b"sensitive-sentinel", raw)
        self.download.assert_not_called()

    def test_native_error_closes_handle(self):
        self.binary.return_value = None
        with (
            patch.object(self.native, "nvmlDeviceGetMemoryInfo", return_value=3),
            self.assertRaisesRegex(Stop, "smi_missing_nvml_memory"),
        ):
            self.experiment().check(self.folder, "readiness")
        self.assertEqual(self.native.ends, 1)

    def test_changed_uuid_denied_before_download(self):
        ex = self.experiment()
        ex.check(self.folder, "readiness")
        self.output.return_value = ROW.replace(UID.encode(), OTHER.encode())
        with self.assertRaisesRegex(Stop, "gpu_identity"):
            ex.check(self.folder, "acquisition", UID)
        result = record.verify(self.archive)
        self.assertEqual(result["readiness"]["stage"], "acquisition")
        self.assertEqual(result["calls"]["unused"], 88)
        self.download.assert_not_called()

    def test_no_implicit_acquisition(self):
        ex = self.experiment()
        with (
            patch("sys.stdin", io.StringIO("")),
            self.assertRaisesRegex(Stop, "approval"),
        ):
            v2.prepare(ex, "1" * 32)
        self.download.assert_not_called()

    def test_visibility(self):
        os.environ["CUDA_VISIBLE_DEVICES"] = "1"
        with self.assertRaisesRegex(Stop, "gpu_visibility"):
            self.experiment().check(self.folder, "readiness")
        self.output.assert_not_called()

    def test_immutable_parent_and_plan(self):
        self.assertEqual(digest(encode(v3.parent_plan())), v3.PARENT)
        self.assertEqual(record.plan(), v2.plan())
        self.assertEqual(record.plan()["parent_plan"], v3.PARENT)
        self.assertEqual(
            record.plan()["limits"], dict(preflight=6, admission=2, study=80)
        )

    def test_no_source_change_on_recheck(self):
        ex = self.experiment()
        ex.check(self.folder, "readiness")
        self.output.side_effect = FileNotFoundError()
        with self.assertRaisesRegex(Stop, "smi_exec"):
            ex.check(self.folder, "acquisition", UID)
        self.assertEqual(record.verify(self.archive)["stop"], "smi_exec")
        self.download.assert_not_called()

    def test_environment_drops_ambient_secrets(self):
        # This test must be independent of the UID owning the test host's /usr.
        with (
            patch.dict(
                os.environ, LD_PRELOAD="secret", LD_LIBRARY_PATH="/tmp", TOKEN="secret"
            ),
            patch("runpy.run_path", return_value=vars(environment)),
            patch.object(environment, "trusted", side_effect=lambda p: p == "/usr/bin"),
        ):
            env = probe.worker_env(self.folder)
            self.assertEqual(env["PATH"], "/usr/bin")
        self.assertNotIn("TOKEN", env)
        self.assertNotIn("LD_PRELOAD", env)
        self.assertNotIn("/tmp", env.get("LD_LIBRARY_PATH", "").split(":"))
        self.assertEqual(env["CUDA_VISIBLE_DEVICES"], "0")

    def test_interrupted_study(self):
        ex = self.experiment()
        ex.check(self.folder, "readiness")
        ex.check(self.folder, "acquisition", UID)
        with httpx.Client(
            base_url="http://127.0.0.1/v1",
            transport=httpx.MockTransport(Script("transport")),
        ) as api:
            ex.attach(api)
            ex.advance("preflight", True)
            ex.advance("admission", True)
            with self.assertRaisesRegex(Stop, "transport"):
                ex.advance("study", True)
        result = record.verify(ex.path)
        self.assertEqual(result["calls"]["uncertain"], 1)
        self.assertEqual(result["calls"]["unused"], 78)
        self.assertEqual(result["decision"]["outcome"], "partial")

    def test_scripted_complete(self):
        self.binary.return_value = None
        ex = self.experiment()
        ex.check(self.folder, "readiness")
        ex.check(self.folder, "acquisition", UID)
        script = Script()
        with httpx.Client(
            base_url="http://127.0.0.1/v1", transport=httpx.MockTransport(script)
        ) as api:
            ex.attach(api)
            for phase in ("preflight", "admission", "study"):
                ex.advance(phase, True)
            result = ex.finish()
        self.assertEqual(result["calls"]["closed_pairs"], 40)
        self.assertEqual(result["calls"]["uncertain"], 0)
        self.assertEqual(script.calls, 88)
        self.download.assert_not_called()


class TestNotebook(unittest.TestCase):
    def test_frozen_overlay(self):
        import ast
        import base64
        import json
        import zlib

        root = Path(__file__).resolve().parents[1]
        path = root / "notebooks/FedRAG_Track_A_Citation_First_Infra_v3_Kaggle.ipynb"
        cells = json.loads(path.read_text())["cells"]
        self.assertEqual(len(cells), 9)
        values = {}
        for cell in cells:
            self.assertFalse(cell.get("outputs") or cell.get("attachments"))
            if cell["cell_type"] != "code":
                continue
            tree = ast.parse("".join(cell["source"]))
            compile(tree, "cell", "exec")
            for stmt in tree.body:
                if isinstance(stmt, ast.Assign) and isinstance(
                    stmt.targets[0], ast.Name
                ):
                    key = stmt.targets[0].id
                    if key.startswith(("APPROVE_", "ALLOW_")) or key in (
                        "RUNTIME",
                        "PLAN",
                        "ADDON_DATA",
                        "ADDON_SHA",
                    ):
                        values[key] = ast.literal_eval(stmt.value)
        self.assertEqual(
            values.pop("RUNTIME"), "554f36439b037dab7d2344174c142255247ce75f"
        )
        self.assertEqual(values.pop("PLAN"), digest(encode(v3.plan())))
        payload = zlib.decompress(
            base64.b64decode(values.pop("ADDON_DATA"), validate=True)
        )
        self.assertEqual(digest(payload), values.pop("ADDON_SHA"))
        self.assertEqual(
            json.loads(payload),
            {
                name: (root / "tests" / name).read_text()
                for name in ("citation_device.py", "citation_infra_v3.py")
            },
        )
        self.assertEqual(len(values), 6)
        self.assertTrue(all(value is False for value in values.values()))
