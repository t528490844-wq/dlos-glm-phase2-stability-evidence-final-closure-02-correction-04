# -*- coding: utf-8 -*-
"""FINAL-CLOSURE-02 · full ZIP structure forensics: exact accounting incl. directory entries."""
import datetime, hashlib, json, os, struct, zipfile

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
DEV_ZIP = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01.zip")
CODELOAD = os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-INDEPENDENT-AUDIT", "_input_archive_main.zip")
SHARDS = [os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-AUDIT-CORRECTION-01", "_shards", x) for x in ("p1", "p2", "p3")]
OUT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02")
PFX = "dlos-glm-round03-phase2-stability-evidence-freeze-01-main/"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def parse_zip_structure(path):
    raw = open(path, "rb").read()
    size = len(raw)
    eocd_pos = raw.rfind(b"PK\x05\x06")
    _, disk, cddisk, n_this, n_total, cd_size, cd_offset, clen = struct.unpack("<4sHHHHIIH", raw[eocd_pos:eocd_pos + 22])
    zip64_locator = raw.find(b"PK\x06\x07", eocd_pos - 20) if eocd_pos >= 20 else -1
    has_zip64 = zip64_locator != -1 and raw[zip64_locator:zip64_locator + 4] == b"PK\x06\x07"
    entries = []
    pos = cd_offset
    for _ in range(n_total):
        f = struct.unpack("<4s6H3I5H2I", raw[pos:pos + 46])
        crc, csize, usize, nlen, elen, clenlen = f[7], f[8], f[9], f[10], f[11], f[12]
        lofs = f[16]
        flags, method = f[4], f[5]
        name = raw[pos + 46:pos + 46 + nlen].decode("utf-8", "replace")
        lo = raw[lofs:lofs + 30]
        g = struct.unpack("<4s5H3I2H", lo)
        lnlen, lelen = g[9], g[10]
        entries.append({"name": name, "is_dir": name.endswith("/"), "method": method, "crc32": format(crc, "08x"),
                        "compressed": csize, "uncompressed": usize, "local_header_offset": lofs,
                        "local_overhead": 30 + lnlen + lelen, "data_descriptor": 16 if (flags & 0x8) else 0,
                        "central_entry_size": 46 + nlen + elen + clenlen, "name_len": nlen, "extra_len": elen,
                        "comment_len": clenlen, "external_attr": f[15], "flags": flags, "local_name_len": lnlen,
                        "local_extra_len": lelen, "version_made_by": f[1], "mtime_dos": (f[6] << 16) | f[5]})
        pos += 46 + nlen + elen + clenlen
    eocd_total = size - (cd_offset + cd_size)
    local_total = sum(e["local_overhead"] + e["compressed"] + e["data_descriptor"] for e in entries)
    central_total = sum(e["central_entry_size"] for e in entries)
    account = {"file_size": size, "local_headers_and_data_total": local_total,
               "central_directory_total": central_total, "eocd_total": eocd_total,
               "accounted_sum": local_total + central_total + eocd_total,
               "unaccounted": size - (local_total + central_total + eocd_total),
               "eocd_comment_len": clen, "entries_declared": n_total, "has_zip64": has_zip64}
    return {"path": path, "file_size": size, "sha256": sha_file(path), "entries": entries, "account": account}

d = parse_zip_structure(DEV_ZIP)
c = parse_zip_structure(CODELOAD)
print("DEV :", d["file_size"], "| accounted", d["account"]["accounted_sum"], "| unaccounted", d["account"]["unaccounted"], "| entries", d["account"]["entries_declared"], "| zip64", d["account"]["has_zip64"])
print("CL  :", c["file_size"], "| accounted", c["account"]["accounted_sum"], "| unaccounted", c["account"]["unaccounted"], "| entries", c["account"]["entries_declared"], "| zip64", c["account"]["has_zip64"])

d_by = {e["name"]: e for e in d["entries"]}
cl_stripped = {e["name"][len(PFX):]: e for e in c["entries"] if e["name"].startswith(PFX)}
content_files = {k: v for k, v in cl_stripped.items() if k in d_by}
extras = {k: v for k, v in cl_stripped.items() if k not in d_by}
dir_entries_c = [e for e in c["entries"] if e["is_dir"]]
dir_entries_d = [e for e in d["entries"] if e["is_dir"]]
print("CL stripped:", len(cl_stripped), "| content files:", len(content_files), "| extras files:", len(extras), "| CL dir entries:", len(dir_entries_c), "| DEV dir entries:", len(dir_entries_d))

zf_d = zipfile.ZipFile(DEV_ZIP)
zf_c = zipfile.ZipFile(CODELOAD)
comparison = []
for name in sorted(content_files):
    e_d, e_c = d_by[name], content_files[name]
    data_d = zf_d.read(name)
    data_c = zf_c.read(PFX + name)
    comparison.append({"path": name, "dev_uncompressed": e_d["uncompressed"], "codeload_uncompressed": e_c["uncompressed"],
                       "dev_sha256": sha_bytes(data_d), "codeload_sha256": sha_bytes(data_c),
                       "crc32_dev": e_d["crc32"], "crc32_codeload": e_c["crc32"],
                       "dev_method": e_d["method"], "codeload_method": e_c["method"],
                       "dev_compressed": e_d["compressed"], "codeload_compressed": e_c["compressed"],
                       "compressed_delta": e_c["compressed"] - e_d["compressed"],
                       "content_identical": (sha_bytes(data_d) == sha_bytes(data_c) and e_d["uncompressed"] == e_c["uncompressed"])})
n_ident = sum(1 for r in comparison if r["content_identical"])
print("59-member identical:", n_ident, "/", len(comparison))

extras_rows = [{"path": k, "uncompressed": v["uncompressed"], "compressed": v["compressed"], "sha256": sha_bytes(zf_c.read(PFX + k)),
                "local_overhead": v["local_overhead"], "central_entry_size": v["central_entry_size"]} for k, v in sorted(extras.items())]
dir_rows = [{"path": e["name"], "local_overhead": e["local_overhead"], "central_entry_size": e["central_entry_size"],
             "name_len": e["name_len"]} for e in c["entries"] if e["is_dir"]]

# exact delta decomposition (all 80 codeload entries vs all 59 dev entries)
def agg(entries, key):
    return sum(e[key] for e in entries)
delta = {}
for key in ("compressed", "local_overhead", "central_entry_size", "data_descriptor", "name_len", "extra_len", "comment_len"):
    delta[key + "__content59_delta"] = agg([content_files[k] for k in content_files], key) - agg([d_by[k] for k in content_files], key)
    delta[key + "__extras3_delta"] = agg(list(extras.values()), key) - 0
    delta[key + "__dirents_delta"] = agg(dir_entries_c, key) - agg(dir_entries_d, key)
delta["eocd_delta"] = c["account"]["eocd_total"] - d["account"]["eocd_total"]
delta["TOTAL"] = sum(delta.values())
delta["raw_size_delta"] = c["file_size"] - d["file_size"]
delta["fully_explained"] = delta["TOTAL"] == delta["raw_size_delta"]
print("DECOMPOSITION:", json.dumps(delta, ensure_ascii=False, indent=1))

shard_parts = [{"path": p, "bytes": os.path.getsize(p), "sha256": sha_file(p)} for p in SHARDS]
zj = zipfile.ZipFile(CODELOAD)
shard_rec = {"parts": shard_parts, "part_sizes_declared": [96000000, 96000000, 95621057],
             "part_sizes_ok": all(p["bytes"] == d_ for p, d_ in zip(shard_parts, [96000000, 96000000, 95621057])),
             "joined_sha256": sha_file(CODELOAD), "joined_matches_declared": sha_file(CODELOAD) == "35ffb5015b3538d782bd8624d241b0226277c65188d7e7b94e4154fd10c28684",
             "zip_testzip_bad": zj.testzip(), "zip_member_count": len(zj.namelist()),
             "zip_path_anomalies": [n for n in zj.namelist() if n.startswith("/") or ".." in n or ":" in n or "\\" in n]}

res = {"schema": ".../final-archive-forensics/v1", "task": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02",
       "generated_at_utc": now(),
       "structure_analysis": {"dev": {"file_size": d["file_size"], "account": d["account"], "dir_entries": len(dir_entries_d)},
                              "codeload": {"file_size": c["file_size"], "account": c["account"], "dir_entries": len(dir_entries_c)},
                              "delta_decomposition": delta},
       "extras_uncompressed_total": sum(e["uncompressed"] for e in extras.values()),
       "extras_rows": extras_rows, "dir_entries_codeload": dir_rows,
       "member_comparison_59": comparison, "member_comparison_identical": n_ident,
       "shard_reconstruction": shard_rec}
json.dump(res, open(os.path.join(OUT, "_p2_archive_forensics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written _p2_archive_forensics.json")
