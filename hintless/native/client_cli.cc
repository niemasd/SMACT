#include <fstream>
#include <iostream>
#include <string>
#include "hintless/native/pir_config.h"
#include "hintless_simplepir/client.h"
static std::string Read(const char*p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
static std::string Hex(const std::string&s){static const char*h="0123456789abcdef";std::string o;for(unsigned char c:s){o+=h[c>>4];o+=h[c&15];}return o;}
static std::string Unhex(const std::string&s){std::string o;for(size_t i=0;i+1<s.size();i+=2)o+=char(std::stoi(s.substr(i,2),nullptr,16));return o;}
int main(int argc,char**argv){
 if(argc!=6){std::cerr<<"usage: pir_client_cli PUBLIC_PARAMS.pb ROWS COLS RECORD_BYTES INDEX\n";return 2;}
 auto ppbytes=Read(argv[1]);hintless_pir::HintlessPirServerPublicParams pp;
 if(!pp.ParseFromString(ppbytes)){std::cerr<<"invalid public params\n";return 1;}
 auto p=pir_taxonomic::MakeParameters(std::stoll(argv[2]),std::stoll(argv[3]),std::stoi(argv[4])*8);
 auto c=hintless_pir::hintless_simplepir::Client::Create(p,pp);
 if(!c.ok()){std::cerr<<c.status();return 1;}
 auto req=(*c)->GenerateRequest(std::stoll(argv[5]));
 if(!req.ok()){std::cerr<<req.status();return 1;}
 std::string wire;req->SerializeToString(&wire);std::cout<<Hex(wire)<<"\n";
 std::string response_hex;if(!std::getline(std::cin,response_hex))return 1;
 hintless_pir::HintlessPirResponse resp;
 if(!resp.ParseFromString(Unhex(response_hex))){std::cerr<<"invalid response\n";return 1;}
 auto rec=(*c)->RecoverRecord(resp);if(!rec.ok()){std::cerr<<rec.status();return 1;}
 std::cout<<Hex(*rec)<<"\n";
}
