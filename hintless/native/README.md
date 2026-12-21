# Native adapters

These adapters use the actual public classes shown in the upstream code:
`Server::Create`, `Database::Append`, `Server::Preprocess`,
`Server::GetPublicParams`, `Server::HandleRequest`, `Client::Create`,
`Client::GenerateRequest`, and `Client::RecoverRecord`.

The stdio server reads the fixed-size bucket file once, appends all records, preprocesses once, writes `pir_public_params.pb`, then accepts one serialized `HintlessPirRequest` per input line (hex) and writes a serialized `HintlessPirResponse` per output line (hex). It never receives a plaintext record index.

Caution: the supplied `pir_config.h` starts from the upstream end-to-end test parameters. Those are example parameters, not a reviewed production parameter set. The `db_rows` and `db_cols` dimensions and record bit size must match the actual padded database. Cryptographic parameters must be reviewed before real deployment.
