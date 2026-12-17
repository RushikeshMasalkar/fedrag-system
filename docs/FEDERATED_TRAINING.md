# Federated retriever training

The verified CPU route constructs Flower 1.46 Message and ArrayRecord instances and invokes a ClientApp sequentially in process. It initializes Flower task identity locally for this route. The ServerApp uses the same orchestration with Grid delivery. Both use the Message API FedAvg strategy for weighted aggregation. They do not mix in a legacy NumPyClient. See the [Flower PyTorch guide](https://flower.ai/docs/framework/tutorial-quickstart-pytorch.html).

Each client checks the global tensor names, shapes, dtypes, finite values, revision-bound digest and algorithm before training. A local example is a query with at least one positive and one negative. All local chunks of known supporting documents form the positive set. Other documents provide lexical-overlap hard negatives. Exact duplicates of positive texts are excluded. Unlabelled relevant documents can still be negatives. Positive chunks from long pages can be noisy.

Loss is logsumexp over all candidate similarities minus logsumexp over positive similarities. Scores use normalized dot products divided by 0.05. Each optimization batch averages separate query losses without cross-query negatives. FedProx adds mu/2 times the sum of squared deviations from the starting parameters once per batch. Global averaging weights each client by eligible query count, independent of epochs. Zero-example clients are excluded. Missing replies abort a round. The fraction setting samples training participants. Evaluation and redistribution include every registered node.

A new global checkpoint is saved before validation. Every client saves its own copy and re-embeds all chunks. An invalid checksum, stale model or incompatible index requires rebuilding. A local validation recall of -1 denotes no local validation question and is excluded from global summaries. Simulation participant IDs in the training report start at 1 and map to zero-based local indices. Communication counts include Flower record bytes for both directions and model redistribution, excluding transport overhead.

## Deployment profile

Use a separate environment for optional Flower simulation. Keep the CPU extra on CPU machines.

```bash
bash run sync --locked --extra cpu --extra simulation
bash run run --no-sync flwr build
bash run run --no-sync flwr federation simulation-config --help
```

Use [Flower simulation](https://flower.ai/docs/framework/how-to-run-simulations.html) with a configured SuperLink and federation. The installed CLI exposes --num-supernodes, --client-resources-num-cpus and --client-resources-num-gpus. For a GPU with one concurrent client, reserve 1 GPU per client. A fraction of 0.5 permits two if memory permits. Ray CPU and GPU resources bound concurrency. Logical clients can outnumber workers. Use an absolute FED_CONFIG with an absolute root accessible in each worker environment. Prepare the partition first. Run flwr run . with the configured federation. Flower builds the training components from src.fedrag.flower. The FAB contains code and config, never include private data paths in the bundle.

For physical silos configure [Flower TLS](https://flower.ai/docs/framework/how-to-enable-tls-connections.html) and authenticated SuperNodes. Provision each silo only with its own numbered directory, identical pinned encoder cache and matching settings. Set FED_CLIENT or the node partition-id, and FED_CONFIG for the worker process. Configure FED_CONFIG on the server with no client mounts. Use absolute paths on each host. Register exactly the configured client count. No client data is bundled into server configuration.

Run the query service inside each silo with its own generator and TLS credentials. Require client certificates using uvicorn --ssl-cert-reqs 2 --ssl-ca-certs plus --ssl-keyfile and --ssl-certfile, or an equivalent authenticating gateway. Configure the coordinator process with FED_URLS as a JSON array of ordered HTTPS base URLs, FED_CA, FED_CERT and FED_KEY as certificate paths. Protect the coordinator itself and limit access to authorized researchers. Never expose admin or simulation externally. Restart clients only after consistent checkpoint delivery. The live multi-node and Ray profiles need deployment testing.

## Update protection

Only plain is accepted. [Flower SecAgg+](https://flower.ai/docs/framework/explanation-ref-secure-aggregation-protocols.html) in this lock uses LegacyContext, FitRes and compatibility conversions in its bundled server workflow. This application uses the newer Grid message strategy. There is no integrated or verified secure aggregation path. Do not deploy with a requirement for hidden individual updates.
