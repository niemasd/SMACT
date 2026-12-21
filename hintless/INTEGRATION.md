# Native HintlessPIR integration boundary

Upstream project: https://github.com/google/hintless_pir  
Paper: https://eprint.iacr.org/2023/1733

The upstream repository is a C++/Bazel project. Build and run its upstream tests first:

```bash
git clone https://github.com/google/hintless_pir third_party/hintless_pir
cd third_party/hintless_pir
CC=clang++ bazel test //...
```

The application adapter must be compiled against the exact upstream revision and its SHELL/Eigen/Abseil dependency graph. Do not guess at serialized protobuf/wire formats or treat an invented JSON wrapper as a PIR request.

## Adapter contract

Implement a native library with these application-level operations:

```cpp
struct PirPublicConfig {
  uint64_t db_rows;
  uint64_t db_cols;
  uint32_t record_bytes;
  // Exact upstream HintlessPIR/LinPIR cryptographic parameters.
};

class PirServer {
 public:
  static PirServer Load(const std::filesystem::path& buckets,
                        const PirPublicConfig& config);
  Bytes HandleSerializedRequest(std::span<const uint8_t> request);
};

class PirClient {
 public:
  static PirClient Create(const PirPublicConfig& config,
                          std::span<const uint8_t> public_parameters);
  Bytes GenerateSerializedRequest(uint64_t record_index);
  Bytes RecoverSerializedResponse(std::span<const uint8_t> response);
};
```

Map these methods to the real upstream `Database`, `Client`, and `Server` APIs. Keep request state per request. In this proof of concept only one request is in flight, so no concurrency or batch protocol is needed.

## Required invariants

- `db_rows * db_cols` equals manifest bucket count after documented padding.
- Upstream record bit size equals `bucket_capacity * 16 * 8`.
- The database is loaded/preprocessed once at server startup.
- Every request index is client-private; never put it in HTTP headers, URL paths, query strings, logs, or metrics.
- HTTP body carries serialized encrypted request; response body carries serialized encrypted response.
- Client recovery yields exactly `record_bytes`.
- The browser verifies bucket contents locally against the requested minimizer.
- Pin the upstream commit SHA and record it in the database manifest/build metadata.

The development server in `server/app.py` is intentionally plaintext and must be replaced, not wrapped, for a secure deployment.
