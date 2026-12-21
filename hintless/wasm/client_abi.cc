// Emscripten C ABI. Caller owns returned buffers and releases with pir_free.
// This intentionally exposes only byte-oriented protobuf messages.
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include "hintless/native/pir_config.h"
#include "hintless_simplepir/client.h"
#include "hintless_simplepir/serialization.pb.h"
namespace {
std::unique_ptr<hintless_pir::hintless_simplepir::Client> client;
}
extern "C" {
int pir_client_init(const uint8_t* pp,size_t pp_len,int64_t rows,int64_t cols,int record_bytes){
  hintless_pir::HintlessPirServerPublicParams p;
  if(!p.ParseFromArray(pp,pp_len))return 1;
  auto params=pir_taxonomic::MakeParameters(rows,cols,record_bytes*8);
  auto c=hintless_pir::hintless_simplepir::Client::Create(params,p);
  if(!c.ok())return 2; client=std::move(c.value()); return 0;
}
int pir_generate_request(int64_t index,uint8_t**out,size_t*out_len){
  if(!client)return 1;auto req=client->GenerateRequest(index);if(!req.ok())return 2;
  std::string s;if(!req->SerializeToString(&s))return 3;
  *out=(uint8_t*)std::malloc(s.size());if(!*out)return 4;
  std::memcpy(*out,s.data(),s.size());*out_len=s.size();return 0;
}
int pir_recover_response(const uint8_t*data,size_t len,uint8_t**out,size_t*out_len){
  if(!client)return 1;hintless_pir::HintlessPirResponse r;
  if(!r.ParseFromArray(data,len))return 2;auto rec=client->RecoverRecord(r);if(!rec.ok())return 3;
  *out=(uint8_t*)std::malloc(rec->size());if(!*out)return 4;
  std::memcpy(*out,rec->data(),rec->size());*out_len=rec->size();return 0;
}
void pir_free(void*p){std::free(p);}
}
