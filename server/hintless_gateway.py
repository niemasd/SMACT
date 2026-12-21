"""HTTP gateway for the persistent native HintlessPIR stdio server."""
import os, subprocess, threading
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

class Worker:
    def __init__(self, command):
        self.proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                   stderr=None,text=True,bufsize=1)
        self.lock=threading.Lock()
    def query(self, request_bytes):
        with self.lock:
            self.proc.stdin.write(request_bytes.hex()+"\n"); self.proc.stdin.flush()
            line=self.proc.stdout.readline().strip()
        if not line or line=="ERR": raise RuntimeError("HintlessPIR worker failed")
        return bytes.fromhex(line)

def create_app(database_dir, worker_command):
    d=Path(database_dir); manifest=(d/"manifest.json").read_text()
    worker=Worker(worker_command)
    app=FastAPI(title="HintlessPIR taxonomic lookup")
    app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["GET","POST"],allow_headers=["*"])
    @app.get("/manifest")
    def get_manifest():
        from fastapi.responses import Response
        return Response(manifest,media_type="application/json")
    @app.get("/taxonomy")
    def get_taxonomy():
        return Response((d/"nodes.dmp").read_bytes(),media_type="application/octet-stream")
    @app.get("/pir/public-params")
    def public_params():
        p=Path("pir_public_params.pb")
        if not p.exists(): raise HTTPException(503,"PIR worker has not emitted public parameters")
        return Response(p.read_bytes(),media_type="application/x-protobuf")
    @app.post("/pir/query")
    async def query(request:Request):
        body=await request.body()
        try: out=worker.query(body)
        except Exception as e: raise HTTPException(500,str(e))
        return Response(out,media_type="application/x-protobuf")
    return app
