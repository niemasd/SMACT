#! /usr/bin/env python3
"""INSECURE development lookup API. Replace with the HintlessPIR adapter."""
import argparse, json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from builder.index import bucket_index
from builder.index import decode_bucket

def create_app(dbdir:Path):
    manifest=json.loads((dbdir/"manifest.json").read_text())
    db=(dbdir/manifest["database_file"]).open("rb")
    app=FastAPI(title="PIR taxonomic classifier — DEV ONLY")
    app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
    @app.get("/manifest")
    def get_manifest():
        return {k:v for k,v in manifest.items() if k not in ("taxonomy_ranks",)}
    @app.get("/taxonomy")
    def taxonomy():
        return (dbdir/"nodes.dmp").read_text()
    @app.get("/dev/bucket/{index}")
    def dev_bucket(index:int):
        """Plaintext test endpoint. This leaks the requested index; NEVER deploy publicly."""
        if not 0 <= index < manifest["bucket_count"]: raise HTTPException(404,"bucket out of range")
        size=manifest["record_bytes"]; db.seek(index*size); raw=db.read(size)
        return {"bucket_index":index,"bucket_hex":raw.hex()}
    return app

def main():
    p=argparse.ArgumentParser(); p.add_argument("--database",required=True); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=8080)
    a=p.parse_args()
    import uvicorn
    uvicorn.run(create_app(Path(a.database)),host=a.host,port=a.port)
if __name__=="__main__": main()
