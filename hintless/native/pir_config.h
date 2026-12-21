#pragma once
#include "hintless_simplepir/parameters.h"
namespace pir_taxonomic {
inline hintless_pir::hintless_simplepir::Parameters MakeParameters(
    int64_t rows, int64_t cols, int record_bits) {
  using namespace hintless_pir;
  using namespace hintless_pir::hintless_simplepir;
  using R = Parameters::RlweInteger;
  return Parameters{
    .db_rows=rows, .db_cols=cols, .db_record_bit_size=record_bits,
    .lwe_secret_dim=1400, .lwe_modulus_bit_size=32,
    .lwe_plaintext_bit_size=8, .lwe_error_variance=8,
    .linpir_params=linpir::RlweParameters<R>{
      .log_n=12,
      .qs={35184371884033ULL,35184371703809ULL},
      .ts={2056193,1990657},
      .gadget_log_bs={16,16},
      .error_variance=8,
      .prng_type=rlwe::PRNG_TYPE_HKDF,
      .rows_per_block=1024
    },
    .prng_type=rlwe::PRNG_TYPE_HKDF
  };
}
}
