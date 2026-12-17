# Data flow
Ingestion and resolution are local administrative operations. The query service returns typed packets with opaque references. Synthesis accepts only those packets. Each client rebuilds its local index on checkpoint distribution. Evaluation reads gold labels and local rankings in the offline harness. Never mount client directories on a production coordinator.
