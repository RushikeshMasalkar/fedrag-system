"""Self-contained SVG small multiples with optional native high-resolution PNG rendering."""

import ctypes as ct
import math
from collections import Counter
from html import escape
from pathlib import Path

Row = tuple[str, float, int | None]


def _png(svg: Path, height: int) -> bool:
    # Both libraries are optional. No third-party image or untrusted markup is loaded.
    try:
        cairo = ct.CDLL("libcairo.so.2")
        rsvg = ct.CDLL("librsvg-2.so.2")
        objects = ct.CDLL("libgobject-2.0.so.0")
    except OSError:
        return False
    cairo.cairo_image_surface_create.restype = ct.c_void_p
    cairo.cairo_create.restype = ct.c_void_p
    rsvg.rsvg_handle_new_from_file.restype = ct.c_void_p
    handle = ct.c_void_p(rsvg.rsvg_handle_new_from_file(bytes(svg), None))
    if not handle:
        return False
    surface = ct.c_void_p(cairo.cairo_image_surface_create(0, 2000, height * 2))
    ctx = ct.c_void_p(cairo.cairo_create(surface))
    try:
        cairo.cairo_scale(ctx, ct.c_double(2), ct.c_double(2))
        return (
            bool(rsvg.rsvg_handle_render_cairo(handle, ctx))
            and cairo.cairo_surface_write_to_png(
                surface, bytes(svg.with_suffix(".png"))
            )
            == 0
        )
    finally:
        cairo.cairo_destroy(ctx)
        cairo.cairo_surface_destroy(surface)
        objects.g_object_unref(handle)


def chart(
    path: Path,
    title: str,
    unit: str,
    rows: list[Row],
    rate: bool = False,
    *,
    unit_interval: bool = False,
) -> list[Path]:
    if not rows:
        return []
    height = 130 + len(rows) * 34
    maximum = 1.0 if rate or unit_interval else max(v for _, v, _ in rows) or 1.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}">',
        '<rect width="100%" height="100%" fill="#f7fafc"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#16314b" font-size="15">',
        f'<text x="28" y="36" font-size="22" font-weight="bold">{escape(title)}</text>',
        f'<text x="28" y="64">{escape(unit)}</text>',
    ]
    for j, (label, value, n) in enumerate(rows):
        y = 89 + j * 34
        color = "#087f80" if j % 2 == 0 else "#345b91"
        text = (
            f"{round(value * n)}/{n}  ({value:.0%})" if rate and n else f"{value:,.3g}"
        )
        if n and not rate:
            text += f"  n={n}"
        parts.extend(
            [
                f'<text x="28" y="{y + 15}">{escape(label)}</text>',
                f'<rect x="266" y="{y}" width="500" height="18" fill="#e0e8ed"/>',
                f'<rect x="266" y="{y}" width="{500 * value / maximum:.3f}" height="18" fill="{color}"/>',
                f'<text x="786" y="{y + 15}">{text}</text>',
            ]
        )
        if rate and n and n >= 30:
            z = 1.96
            center = value + z * z / (2 * n)
            delta = z * math.sqrt(value * (1 - value) / n + z * z / (4 * n * n))
            lo, hi = (
                266 + 500 * (center + d) / (1 + z * z / n) for d in (-delta, delta)
            )
            parts.append(
                f'<path d="M{lo} {y + 9} H{hi}" stroke="#0b1822" stroke-width="3"/>'
            )
    note = (
        "Bars start at zero. Rates omit undefined rows. Lines for n ≥ 30 show descriptive Wilson bounds."
        if rate
        else "Bars start at zero. Only observed quantities are shown."
    )
    parts.append(
        f'<text x="28" y="{height - 15}" font-size="13">{note}</text></g></svg>'
    )
    path.write_text("".join(parts))
    return [path, path.with_suffix(".png")] if _png(path, height) else [path]


def figures(folder: Path, summary: dict, tables: dict, manifest: dict) -> list[Path]:
    dest = folder / "figures"
    dest.mkdir()
    paths = []

    def plot(
        name: str, title: str, unit: str, rows: list[Row], rate: bool = False
    ) -> None:
        label = "Test only · " if manifest["status"] == "offline_mock" else ""
        paths.extend(chart(dest / (name + ".svg"), label + title, unit, rows, rate))

    scenarios = tables["scenario"]
    for key, title in (
        ("em", "Global exact match on answerable questions"),
        ("answered", "Global answer coverage"),
        ("conflict_ok", "Conflict decision matches the record design"),
    ):
        plot(
            key,
            title,
            "Query instances by scenario",
            [
                (s["scenario"], s[key], s[key + "_n"])
                for s in scenarios
                if s[key] is not None
            ],
            True,
        )
    plot(
        "abstention",
        "Abstention by scenario",
        "Local valid packets and complete global decisions",
        [
            (s["scenario"] + " " + label, s[k], s[d])
            for s in scenarios
            for label, k, d in [
                ("local", "local_abstain", "local_n"),
                ("global", "abstain", "abstain_n"),
            ]
            if s[k] is not None
        ],
        True,
    )
    support = Counter(
        x["support"]
        for x in tables["aggregation"]
        if x["threshold"] == manifest["plan"]["min_support"]
    )
    plot(
        "support",
        "Accepted independent support",
        "Number of completed query instances",
        [(str(n) + " clients", v, None) for n, v in sorted(support.items())],
    )
    plot(
        "retrieval",
        "Macro document recall by method",
        "Mean recall per eligible client-query pair",
        [
            (f"{m} @ {k}", r[f"recall{k}"], r["recall1_n"])
            for m, r in summary["retrieval"].items()
            for k in (1, 3, 5)
            if r["recall1_n"]
        ],
    )
    plot(
        "hits",
        "Generation-window hit rate",
        "Client-query pairs with local gold",
        [
            (m, r["hit"], r["hit_n"])
            for m, r in summary["retrieval"].items()
            if r["hit_n"]
        ],
        True,
    )
    plot(
        "latency",
        "Client generation stage",
        "Mean seconds per invocation including validation and empty routes",
        [
            (
                f"Client {r['client']}",
                r["generation_stage_s_mean"],
                r["generation_stage_s_n"],
            )
            for r in tables["client"]
            if r.get("generation_stage_s_n")
        ],
    )
    if summary["generation"]:
        retrieval = summary["retrieval"][manifest["plan"]["retrieval"]]
        generation = summary["generation"]
        plot(
            "stages",
            "Retrieval and generation",
            "Mean seconds per client-query pair",
            [
                ("Retrieval", retrieval["retrieval_s"], retrieval["pairs"]),
                (
                    "Generation",
                    generation["generation_stage_s_mean"],
                    generation["client_queries"],
                ),
            ],
        )
        plot(
            "bytes",
            "Simulated inference payload",
            "Total serialized bytes, including failed routes",
            [(r["scenario"], r["communication_bytes"], None) for r in scenarios],
        )
    mem: list[Row] = [
        (label, manifest[k] / unit, None)
        for label, k, unit in [
            ("Process tree RSS", "peak_rss_bytes", 2**30),
            ("GPU used", "peak_vram_mib", 1024),
            ("Host used", "peak_host_used_bytes", 2**30),
        ]
        if manifest.get(k) is not None
    ]
    plot(
        "memory",
        "Sampled peaks in this invocation",
        "GiB, separate scopes, do not sum",
        mem,
    )
    if len(summary["by_threshold"]) > 1:
        for field, label in (("em", "Exact match"), ("answered", "Answer coverage")):
            plot(
                "quorum_" + field,
                label + " by minimum support",
                "Paired decisions on the same validated packets",
                [
                    (f"Threshold {t}", r[field], r[field + "_n"])
                    for t, r in summary["by_threshold"].items()
                    if r[field + "_n"]
                ],
                True,
            )
    return paths
