// Persistent line-oriented adapter. Input/output are hex-encoded protobufs.
// One request per line; database is loaded and preprocessed exactly once.
#include <fstream>
#include <iostream>
#include <memory>
#include <string>
#include <vector>
#include "hintless/native/pir_config.h"
#include "hintless_simplepir/server.h"

static std::string Unhex(const std::string& s) {
  std::string o; if(s.size()%2) throw std::runtime_error("odd hex");
  for(size_t i=0;i<s.size();i+=2) o.push_back(static_cast<char>(std::stoi(s.substr(i,2),nullptr,16)));
  return o;
}
static std::string Hex(const std::string& s) {
  static const char* h="0123456789abcdef"; std::string o; o.reserve(s.size()*2);
  for(unsigned char c:s){o.push_back(h[c>>4]);o.push_back(h[c&15]);} return o;
}
int main(int argc,char**argv) {
  if(argc!=5){std::cerr<<"usage: pir_server_stdio BUCKETS.bin ROWS COLS RECORD_BYTES\n";return 2;}
  const int64_t rows=std::stoll(argv[2]), cols=std::stoll(argv[3]);
  const int record_bytes=std::stoi(argv[4]);
  auto params=pir_taxonomic::MakeParameters(rows,cols,record_bytes*8);
  auto server_or=hintless_pir::hintless_simplepir::Server::Create(params);
  if(!server_or.ok()){std::cerr<<server_or.status();return 1;}
  auto server=std::move(server_or.value());
  std::ifstream db(argv[1],std::ios::binary);
  if(!db){std::cerr<<"cannot open bucket database\n";return 1;}
  std::string record(record_bytes,'\0');
  for(int64_t i=0;i<rows*cols;i++){
    db.read(record.data(),record_bytes);
    if(db.gcount()==0) record.assign(record_bytes,'\0');
    else if(db.gcount()!=record_bytes){std::cerr<<"truncated database\n";return 1;}
    auto st=server->GetDatabase()->Append(record);
    if(!st.ok()){std::cerr<<st;return 1;}
  }
  auto st=server->Preprocess(); if(!st.ok()){std::cerr<<st;return 1;}
  std::string pp;
  if(!server->GetPublicParams().SerializeToString(&pp)){std::cerr<<"public params serialization failed\n";return 1;}
  std::ofstream pub("pir_public_params.pb",std::ios::binary);pub.write(pp.data(),pp.size());pub.close();
  std::string line;
  while(std::getline(std::cin,line)){
    try {
      hintless_pir::HintlessPirRequest req;
      if(!req.ParseFromString(Unhex(line))){std::cout<<"ERR\n"<<std::flush;continue;}
      auto response=server->HandleRequest(req);
      if(!response.ok()){std::cout<<"ERR\n"<<std::flush;continue;}
      std::string wire; response->SerializeToString(&wire);
      std::cout<<Hex(wire)<<"\n"<<std::flush;
    } catch(...) { std::cout<<"ERR\n"<<std::flush; }
  }
}
