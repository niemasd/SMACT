export async function createPirClient(server, manifest) {
  const paramsResponse = await fetch(`${server}/pir/public-params`);
  if (!paramsResponse.ok) {
    throw new Error(`Could not load PIR public parameters (HTTP ${paramsResponse.status})`);
  }
  const publicParams = new Uint8Array(await paramsResponse.arrayBuffer());
  if (publicParams.byteLength === 0) {
    throw new Error("PIR public parameters are empty");
  }

  if (typeof globalThis.createPirModule !== "function") {
    throw new Error("The generated WebAssembly module createPirModule is not loaded");
  }
  const Module = await globalThis.createPirModule();
  const { _malloc: malloc, _free: free } = Module;

  const paramsPtr = malloc(publicParams.byteLength);
  if (!paramsPtr) throw new Error("Could not allocate memory for PIR public parameters");
  let initResult;
  try {
    Module.HEAPU8.set(publicParams, paramsPtr);
    initResult = Module._pir_client_init(
      paramsPtr,
      publicParams.byteLength,
      BigInt(manifest.db_rows),
      BigInt(manifest.db_cols),
      manifest.record_bytes,
    );
  } finally {
    free(paramsPtr);
  }
  if (initResult !== 0) {
    throw new Error(`PIR client initialization failed: ${initResult}`);
  }

  function copyToHeap(bytes) {
    const pointer = malloc(bytes.byteLength);
    if (!pointer) throw new Error("WebAssembly memory allocation failed");
    Module.HEAPU8.set(bytes, pointer);
    return pointer;
  }

  function copyFromHeap(pointer, length) {
    if (!pointer || length < 0) throw new Error("Invalid WebAssembly output buffer");
    return Module.HEAPU8.slice(pointer, pointer + length);
  }

  return {
    async lookup(index) {
      const outputPointerPointer = malloc(4);
      const outputLengthPointer = malloc(4);
      if (!outputPointerPointer || !outputLengthPointer) {
        if (outputPointerPointer) free(outputPointerPointer);
        if (outputLengthPointer) free(outputLengthPointer);
        throw new Error("Could not allocate PIR output pointers");
      }

      let requestPointer = 0;
      let responsePointer = 0;
      let recordPointer = 0;
      try {
        let result = Module._pir_generate_request(
          BigInt(index),
          outputPointerPointer,
          outputLengthPointer,
        );
        if (result !== 0) {
          throw new Error(`PIR request generation failed: ${result}`);
        }

        requestPointer = Module.HEAPU32[outputPointerPointer >> 2];
        const requestLength = Module.HEAPU32[outputLengthPointer >> 2];
        const request = copyFromHeap(requestPointer, requestLength);
        Module._pir_free(requestPointer);
        requestPointer = 0;

        const response = await fetch(`${server}/pir/query`, {
          method: "POST",
          headers: { "Content-Type": "application/x-protobuf" },
          body: request,
        });
        if (!response.ok) {
          throw new Error(`PIR query failed (HTTP ${response.status})`);
        }

        const responseBytes = new Uint8Array(await response.arrayBuffer());
        responsePointer = copyToHeap(responseBytes);
        result = Module._pir_recover_response(
          responsePointer,
          responseBytes.byteLength,
          outputPointerPointer,
          outputLengthPointer,
        );
        free(responsePointer);
        responsePointer = 0;
        if (result !== 0) {
          throw new Error(`PIR response recovery failed: ${result}`);
        }

        recordPointer = Module.HEAPU32[outputPointerPointer >> 2];
        const recordLength = Module.HEAPU32[outputLengthPointer >> 2];
        const record = copyFromHeap(recordPointer, recordLength);
        Module._pir_free(recordPointer);
        recordPointer = 0;

        if (record.byteLength !== manifest.record_bytes) {
          throw new Error(
            `Recovered record has ${record.byteLength} bytes; ` +
            `expected ${manifest.record_bytes}`,
          );
        }
        return record;
      } finally {
        if (requestPointer) Module._pir_free(requestPointer);
        if (responsePointer) free(responsePointer);
        if (recordPointer) Module._pir_free(recordPointer);
        free(outputPointerPointer);
        free(outputLengthPointer);
      }
    },
  };
}
