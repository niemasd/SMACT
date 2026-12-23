
export async function createPirClient(server, manifest) {
  const pp = await (await fetch(`${server}/pir/public-params`)).arrayBuffer();
  const Module = await createPirModule();
  const alloc = Module._malloc, free = Module._free;
  const pptr=alloc(pp.byteLength); Module.HEAPU8.set(new Uint8Array(pp),pptr);
  const init=Module._pir_client_init(pptr,pp.byteLength,BigInt(manifest.db_rows),BigInt(manifest.db_cols),manifest.record_bytes);
  free(pptr); if(init!==0) throw new Error(`PIR client init failed: ${init}`);
  function bytesToHeap(bytes){const p=alloc(bytes.byteLength);Module.HEAPU8.set(bytes,p);return p}
  function readHeap(p,n){return Module.HEAPU8.slice(p,p+n)}
  return {
    async lookup(index) {
      let outPtrPtr=alloc(4), outLenPtr=alloc(4);
      let rc=Module._pir_generate_request(BigInt(index),outPtrPtr,outLenPtr);
      if(rc!==0) throw new Error(`PIR request generation failed: ${rc}`);
      let reqPtr=Module.HEAPU32[outPtrPtr>>2], reqLen=Module.HEAPU32[outLenPtr>>2];
      let req=readHeap(reqPtr,reqLen);Module._pir_free(reqPtr);
      const response=await fetch(`${server}/pir/query`,{method:"POST",headers:{"Content-Type":"application/x-protobuf"},body:req});
      if(!response.ok) throw new Error(`PIR HTTP ${response.status}`);
      const resp=new Uint8Array(await response.arrayBuffer()), respPtr=bytesToHeap(resp);
      rc=Module._pir_recover_response(respPtr,resp.length,outPtrPtr,outLenPtr);free(respPtr);
      if(rc!==0) throw new Error(`PIR response recovery failed: ${rc}`);
      const recPtr=Module.HEAPU32[outPtrPtr>>2], recLen=Module.HEAPU32[outLenPtr>>2];
      const record=readHeap(recPtr,recLen);Module._pir_free(recPtr);
      free(outPtrPtr);free(outLenPtr);return record;
    }
  };
}
