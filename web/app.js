import { createPirClient } from "./pir_transport.js";
const $ = id => document.getElementById(id);

class LRU {
  constructor(maxBytes) {
    this.max = maxBytes;
    this.bytes = 0;
    this.map = new Map();
  }
  get(key) {
    if (!this.map.has(key)) return null;
    const value = this.map.get(key);
    this.map.delete(key);
    this.map.set(key, value);
    return value;
  }
  set(key, value) {
    const size = value.byteLength;
    if (this.map.has(key)) {
      this.bytes -= this.map.get(key).byteLength;
      this.map.delete(key);
    }
    if (size > this.max) return;
    while (this.bytes + size > this.max && this.map.size > 0) {
      const oldest = this.map.keys().next().value;
      this.bytes -= this.map.get(oldest).byteLength;
      this.map.delete(oldest);
    }
    this.map.set(key, value);
    this.bytes += size;
  }
}

const DNA = { A: 0, C: 1, G: 2, T: 3 };

function revcomp(code, length) {
  let result = 0n;
  for (let i = 0; i < length; i++) {
    result = (result << 2n) | (3n - (code & 3n));
    code >>= 2n;
  }
  return result;
}

function canonical(sequence) {
  let code = 0n;
  for (const base of sequence) {
    if (!(base in DNA)) return null;
    code = (code << 2n) | BigInt(DNA[base]);
  }
  const reverse = revcomp(code, sequence.length);
  return code < reverse ? code : reverse;
}

function spacedMask(length, spaces) {
  const pattern = "1".repeat(length - 2 * spaces) + "01".repeat(spaces);
  let mask = 0n;
  for (const bit of pattern) {
    mask = (mask << 2n) | (bit === "1" ? 3n : 0n);
  }
  return mask;
}

function getMinimizers(sequence, k, l, spaces) {
  const mask = spacedMask(l, spaces);
  const output = [];
  for (let i = 0; i + k <= sequence.length; i++) {
    const kmer = sequence.slice(i, i + k);
    if (!/^[ACGT]+$/.test(kmer)) continue;
    let best = null;
    for (let j = 0; j + l <= kmer.length; j++) {
      const value = canonical(kmer.slice(j, j + l)) & mask;
      if (best === null || value < best) best = value;
    }
    if (best !== null && (output.length === 0 || output.at(-1) !== best)) {
      output.push(best);
    }
  }
  return output;
}

function bucketIndex(minimizer, seed, count) {
  let value = (minimizer ^ BigInt(seed)) & ((1n << 64n) - 1n);
  value ^= value >> 30n;
  value = (value * 0xbf58476d1ce4e5b9n) & ((1n << 64n) - 1n);
  value ^= value >> 27n;
  value = (value * 0x94d049bb133111ebn) & ((1n << 64n) - 1n);
  value ^= value >> 31n;
  return Number(value % BigInt(count));
}

function parseFastq(text) {
  const lines = text.replace(/\r/g, "").split("\n");
  const reads = [];
  for (let i = 0; i + 3 < lines.length; i += 4) {
    if (!lines[i]) continue;
    if (!lines[i].startsWith("@") || !lines[i + 2].startsWith("+")) {
      throw new Error(`Malformed FASTQ record near line ${i + 1}`);
    }
    const sequence = lines[i + 1].trim().toUpperCase();
    const quality = lines[i + 3].trim();
    if (sequence.length !== quality.length) {
      throw new Error(`Sequence/quality length mismatch for ${lines[i].slice(1)}`);
    }
    reads.push({ name: lines[i].slice(1), sequence, quality });
  }
  return reads;
}

function parseNodes(text) {
  const parents = new Map();
  for (const line of text.split("\n")) {
    const fields = line.split("|").map(value => value.trim());
    if (fields.length >= 2 && fields[0]) {
      parents.set(Number(fields[0]), Number(fields[1]));
    }
  }
  return parents;
}

function depth(taxid, parents) {
  let result = 0;
  const seen = new Set();
  while (parents.has(taxid) && parents.get(taxid) !== taxid && !seen.has(taxid)) {
    seen.add(taxid);
    taxid = parents.get(taxid);
    result++;
  }
  return result;
}

function classify(taxids, parents) {
  const scores = new Map();
  for (const id of taxids) {
    if (!id) continue;
    let current = id;
    const seen = new Set();
    while (!seen.has(current)) {
      seen.add(current);
      scores.set(current, (scores.get(current) || 0) + 1);
      const parent = parents.get(current);
      if (parent === undefined || parent === current) break;
      current = parent;
    }
  }
  let best = 1;
  let bestScore = -1;
  for (const [id, score] of scores) {
    if (score > bestScore || (score === bestScore && depth(id, parents) > depth(best, parents))) {
      best = id;
      bestScore = score;
    }
  }
  return best;
}

async function main() {
  const server = $("server").value.replace(/\/$/, "");
  const file = $("fastq").files[0];
  if (!file) {
    $("status").textContent = "Choose a FASTQ file.";
    return;
  }

  $("status").textContent = "Loading manifest and taxonomy…";
  const [manifestResponse, taxonomyResponse] = await Promise.all([
    fetch(server + "/manifest"),
    fetch(server + "/taxonomy"),
  ]);
  if (!manifestResponse.ok || !taxonomyResponse.ok) {
    throw new Error("Could not load server manifest/taxonomy");
  }
  const manifest = await manifestResponse.json();
  const parents = parseNodes(await taxonomyResponse.text());
  const pir = await createPirClient(server, manifest);
  const cache = new LRU(Number($("cache").value) * 1024 * 1024);
  const reads = parseFastq(await file.text());
  let totalHits = 0;
  let completed = 0;
  $("results").innerHTML = "";

  for (const read of reads) {
    const minimizers = getMinimizers(
      read.sequence,
      manifest.k,
      manifest.l,
      manifest.minimizer_spaces,
    );
    const taxids = [];
    let cacheHits = 0;

    for (const minimizer of minimizers) {
      const index = bucketIndex(minimizer, manifest.seed, manifest.bucket_count);
      let raw = cache.get(index);
      if (raw) {
        cacheHits++;
      } else {
        raw = await pir.lookup(index);
        cache.set(index, raw);
      }

      const view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
      for (let offset = 0; offset < raw.length; offset += 16) {
        const key = view.getBigUint64(offset, true);
        const flags = view.getUint32(offset + 12, true);
        if ((flags & 1) !== 0 && key === minimizer) {
          taxids.push(view.getUint32(offset + 8, true));
          break;
        }
      }
    }

    const taxid = classify(taxids, parents);
    const row = document.createElement("tr");
    for (const value of [read.name, taxid, minimizers.length, cacheHits]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    $("results").append(row);
    totalHits += cacheHits;
    completed++;
    $("status").textContent =
      `Processed ${completed}/${reads.length} reads. ` +
      `Local cache hits: ${totalHits}. Requests are sequential.`;
  }
}

$("run").addEventListener("click", () => {
  main().catch(error => {
    $("status").textContent = "Error: " + error.message;
  });
});
