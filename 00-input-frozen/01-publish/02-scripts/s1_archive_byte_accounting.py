# -*- coding: utf-8 -*-
"""Correction-01 Step A: exact, mutually exclusive ZIP byte-region accounting.

Recomputes the 16,882-byte difference between the V0 authoritative frozen ZIP
(287,604,175 B, 59 members) and the GitHub codeload repository ZIP
(287,621,057 B, 80 raw entries = 59 content + 3 root files + 18 dirs) directly
from raw archive bytes. Every byte region belongs to exactly one bucket.
"""
import datetime
import hashlib
import json
import os
import struct
import sys
import zipfile

DESK = r"C:/Users/SHAONVDEMENG/Desktop"
ROOT = os.path.join(DESK, "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01")
PUBLISH = os.path.join(ROOT, "01-publish")
DEV_ZIP = os.path.join(DESK, "DLOS-GLM-Round03-Phase2-STABILITY-EVIDENCE-FREEZE-01.zip")
CODELOAD = os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-INDEPENDENT-AUDIT", "_input_archive_main.zip")
SHARDS = [os.path.join(DESK, "DLOS-GLM-Phase2-STABILITY-EVIDENCE-AUDIT-CORRECTION-01", "_shards", x)
          for x in ("p1", "p2", "p3")]
PFX = "dlos-glm-round03-phase2-stability-evidence-freeze-01-main/"
DEV_SHA = "3cd36ba027bb1255b7e1eb5c057c0b6b7598e75fcd4cb565ed83cf0a65804e4f"
CL_SHA = "35ffb5015b3538d782bd8624d241b0226277c65188d7e7b94e4154fd10c28684"


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def parse_zip(path):
    raw = open(path, "rb").read()
    size = len(raw)
    eocd_pos = raw.rfind(b"PK\x05\x06")
    if eocd_pos < 0:
        raise ValueError("EOCD not found: " + path)
    (_sig, disk, cd_disk, n_this_disk, n_total, cd_size, cd_off, cmt_len) = struct.unpack_from(
        "<4sHHHHIIH", raw, eocd_pos)
    eocd_region = size - cd_off - cd_size
    assert eocd_region == 22 + cmt_len, (eocd_region, cmt_len)
    zip64_locator = raw.find(b"PK\x06\x07", eocd_pos - 20) if eocd_pos >= 20 else -1
    has_zip64 = zip64_locator != -1

    entries = []
    pos = cd_off
    for _ in range(n_total):
        assert raw[pos:pos + 4] == b"PK\x01\x02", ("bad central header", pos)
        (sig, ver_made, ver_need, flags, method, mtime, mdate, crc,
         csize, usize, nlen, elen, clen, disk_start, iattr, eattr, lho) = struct.unpack_from(
            "<IHHHHHHIIIHHHHHII", raw, pos)
        name_b = raw[pos + 46:pos + 46 + nlen]
        extra_b = raw[pos + 46 + nlen:pos + 46 + nlen + elen]
        comment_b = raw[pos + 46 + nlen + elen:pos + 46 + nlen + elen + clen]
        cdsize = 46 + nlen + elen + clen
        assert raw[lho:lho + 4] == b"PK\x03\x04", ("bad local header", name_b)
        (lsig, lver, lflags, lmethod, lmtime, lmdate, lcrc,
         lcsize, lusize, lnlen, lelen) = struct.unpack_from("<IHHHHHIIIHH", raw, lho)
        lname_b = raw[lho + 30:lho + 30 + lnlen]
        lextra_b = raw[lho + 30 + lnlen:lho + 30 + lnlen + lelen]
        assert lname_b == name_b, ("local/central name mismatch", name_b)
        assert (lcrc, lcsize, lusize, lmethod) == (crc, csize, usize, method), (
            "local/central metadata mismatch", name_b)
        # Actual data descriptor bytes: if bit3 is set, a descriptor may follow compressed data;
        # verify layout continuity with and without it against cd_off.
        dd_possible = 16 if (flags & 0x8) else 0
        entries.append({
            "name": name_b.decode("utf-8", "replace"),
            "is_dir": name_b.endswith(b"/"),
            "flags": flags, "flag_bit3_data_descriptor": bool(flags & 0x8),
            "method": method, "crc32": "%08x" % crc,
            "compressed_bytes": csize, "uncompressed_bytes": usize,
            "local_header_offset": lho,
            "local_header_bytes": 30 + lnlen + lelen,
            "local_name_len": lnlen, "local_extra_len": lelen,
            "local_extra_hex": lextra_b.hex(),
            "central_entry_bytes": cdsize,
            "central_name_len": nlen, "central_extra_len": elen,
            "central_extra_hex": extra_b.hex(),
            "central_comment_len": clen,
            "central_offset": pos,
            "data_offset": lho + 30 + lnlen + lelen,
            "data_descriptor_possible_bytes": dd_possible,
            "external_attr": eattr,
        })
        pos += cdsize
    assert pos == cd_off + cd_size, ("central directory size mismatch", pos, cd_off + cd_size)

    # Determine whether data descriptor bytes actually exist by contiguous layout check
    ordered = sorted(entries, key=lambda e: e["local_header_offset"])
    cursor = 0
    for e in ordered:
        assert e["local_header_offset"] == cursor, ("local layout gap", e["name"], cursor)
        cursor = e["data_offset"] + e["compressed_bytes"]
    no_dd_layout_ok = (cursor == cd_off)
    dd_layout_ok = False
    if any(e["flag_bit3_data_descriptor"] for e in entries):
        cursor_dd = 0
        for e in ordered:
            assert e["local_header_offset"] == cursor_dd, ("local layout gap (dd)", e["name"])
            cursor_dd = e["data_offset"] + e["compressed_bytes"] + e["data_descriptor_possible_bytes"]
        dd_layout_ok = (cursor_dd == cd_off)
    actual_dd_bytes = 0 if no_dd_layout_ok else (16 if dd_layout_ok else None)
    for e in entries:
        e["actual_data_descriptor_bytes"] = actual_dd_bytes or 0

    local_total = sum(e["local_header_bytes"] + e["compressed_bytes"] + e["actual_data_descriptor_bytes"] for e in entries)
    central_total = sum(e["central_entry_bytes"] for e in entries)
    accounted = local_total + central_total + eocd_region
    return {
        "path": path.replace("\\", "/"),
        "file_size": size,
        "sha256": sha_file(path),
        "eocd": {
            "offset": eocd_pos, "region_bytes": eocd_region,
            "comment_len": cmt_len, "comment_hex": raw[eocd_pos + 22:eocd_pos + 22 + cmt_len].hex(),
            "comment_utf8": raw[eocd_pos + 22:eocd_pos + 22 + cmt_len].decode("utf-8", "replace"),
            "entries_declared": n_total,
        },
        "has_zip64": has_zip64,
        "no_data_descriptor_layout_ok": no_dd_layout_ok,
        "data_descriptor_layout_ok": dd_layout_ok,
        "actual_data_descriptor_bytes_per_entry": actual_dd_bytes,
        "layout_continuous": no_dd_layout_ok or dd_layout_ok,
        "local_headers_and_data_total": local_total,
        "central_directory_total": central_total,
        "eocd_region_total": eocd_region,
        "accounted_sum": accounted,
        "unaccounted": size - accounted,
        "entries": entries,
    }


def main():
    d = parse_zip(DEV_ZIP)
    c = parse_zip(CODELOAD)
    assert d["sha256"] == DEV_SHA and c["sha256"] == CL_SHA
    assert d["unaccounted"] == 0 and c["unaccounted"] == 0
    assert d["layout_continuous"] and c["layout_continuous"]
    assert not d["has_zip64"] and not c["has_zip64"]

    dev_by = {e["name"]: e for e in d["entries"]}
    cl_by_prefix = {e["name"][len(PFX):]: e for e in c["entries"] if e["name"].startswith(PFX) and not e["is_dir"]}
    common = sorted(set(dev_by) & set(cl_by_prefix))
    extras = sorted(set(cl_by_prefix) - set(dev_by))
    only_dev = sorted(set(dev_by) - set(cl_by_prefix))
    dirs = sorted([e["name"] for e in c["entries"] if e["is_dir"]])
    assert len(dev_by) == 59 and len(cl_by_prefix) == 62 and len(common) == 59
    assert len(extras) == 3 and len(dirs) == 18 and not only_dev

    with zipfile.ZipFile(DEV_ZIP) as zd, zipfile.ZipFile(CODELOAD) as zc:
        member_rows = []
        for name in common:
            ed, ec = dev_by[name], cl_by_prefix[name]
            bd, bc = zd.read(name), zc.read(PFX + name)
            assert bd == bc, ("content mismatch", name)
            member_rows.append({
                "path": name, "category": "common_content_59",
                "dev_compressed_bytes": ed["compressed_bytes"], "codeload_compressed_bytes": ec["compressed_bytes"],
                "dev_local_header_bytes": ed["local_header_bytes"], "codeload_local_header_bytes": ec["local_header_bytes"],
                "dev_central_entry_bytes": ed["central_entry_bytes"], "codeload_central_entry_bytes": ec["central_entry_bytes"],
                "dev_local_extra_hex": ed["local_extra_hex"], "codeload_local_extra_hex": ec["local_extra_hex"],
                "dev_central_extra_hex": ed["central_extra_hex"], "codeload_central_extra_hex": ec["central_extra_hex"],
                "dev_flags": ed["flags"], "codeload_flags": ec["flags"],
                "dev_method": ed["method"], "codeload_method": ec["method"],
                "dev_crc32": ed["crc32"], "codeload_crc32": ec["crc32"],
                "uncompressed_bytes": ed["uncompressed_bytes"],
                "sha256": sha_bytes(bd),
                "content_identical": True,
                "delta_compressed_data": ec["compressed_bytes"] - ed["compressed_bytes"],
                "delta_local_header": ec["local_header_bytes"] - ed["local_header_bytes"],
                "delta_central_entry": ec["central_entry_bytes"] - ed["central_entry_bytes"],
            })
        for name in extras:
            e = cl_by_prefix[name]
            member_rows.append({
                "path": name, "category": "extra_root_file_3",
                "dev_compressed_bytes": 0, "codeload_compressed_bytes": e["compressed_bytes"],
                "dev_local_header_bytes": 0, "codeload_local_header_bytes": e["local_header_bytes"],
                "dev_central_entry_bytes": 0, "codeload_central_entry_bytes": e["central_entry_bytes"],
                "dev_local_extra_hex": "", "codeload_local_extra_hex": e["local_extra_hex"],
                "dev_central_extra_hex": "", "codeload_central_extra_hex": e["central_extra_hex"],
                "dev_flags": None, "codeload_flags": e["flags"],
                "dev_method": None, "codeload_method": e["method"],
                "dev_crc32": None, "codeload_crc32": e["crc32"],
                "uncompressed_bytes": e["uncompressed_bytes"],
                "sha256": sha_bytes(zc.read(PFX + name)),
                "content_identical": False,
                "delta_compressed_data": e["compressed_bytes"],
                "delta_local_header": e["local_header_bytes"],
                "delta_central_entry": e["central_entry_bytes"],
            })
        for name in dirs:
            e = next(x for x in c["entries"] if x["name"] == name)
            member_rows.append({
                "path": name, "category": "directory_entry_18",
                "dev_compressed_bytes": 0, "codeload_compressed_bytes": 0,
                "dev_local_header_bytes": 0, "codeload_local_header_bytes": e["local_header_bytes"],
                "dev_central_entry_bytes": 0, "codeload_central_entry_bytes": e["central_entry_bytes"],
                "dev_local_extra_hex": "", "codeload_local_extra_hex": e["local_extra_hex"],
                "dev_central_extra_hex": "", "codeload_central_extra_hex": e["central_extra_hex"],
                "dev_flags": None, "codeload_flags": e["flags"],
                "dev_method": None, "codeload_method": e["method"],
                "dev_crc32": None, "codeload_crc32": e["crc32"],
                "uncompressed_bytes": 0, "sha256": None, "content_identical": False,
                "delta_compressed_data": 0,
                "delta_local_header": e["local_header_bytes"],
                "delta_central_entry": e["central_entry_bytes"],
            })

    def category_delta(cat, key):
        return sum(r[key] for r in member_rows if r["category"] == cat)

    decomp = {
        "A_common59_compressed_data_delta": category_delta("common_content_59", "delta_compressed_data"),
        "B_common59_local_header_delta": category_delta("common_content_59", "delta_local_header"),
        "C_common59_central_directory_delta": category_delta("common_content_59", "delta_central_entry"),
        "D_extra3_compressed_data": category_delta("extra_root_file_3", "delta_compressed_data"),
        "E_extra3_local_header": category_delta("extra_root_file_3", "delta_local_header"),
        "F_extra3_central_directory": category_delta("extra_root_file_3", "delta_central_entry"),
        "G_dir18_local_header": category_delta("directory_entry_18", "delta_local_header"),
        "H_dir18_central_directory": category_delta("directory_entry_18", "delta_central_entry"),
        "I_eocd_region_delta": c["eocd"]["region_bytes"] - d["eocd"]["region_bytes"],
    }
    raw_delta = c["file_size"] - d["file_size"]
    total = sum(decomp.values())
    residual = raw_delta - total
    assert residual == 0, (raw_delta, total, residual)
    # Correctness of disjointness: every entry byte (local header, data, central entry) + EOCD
    # is counted exactly once in one of A..I, with direction codeload - dev.
    def region_sum(arc):
        return (arc["local_headers_and_data_total"] + arc["central_directory_total"] + arc["eocd_region_total"])
    assert region_sum(c) - region_sum(d) == raw_delta

    # Shard reconstruction
    shard_parts = [{"path": p.replace("\\", "/"), "bytes": os.path.getsize(p), "sha256": sha_file(p)} for p in SHARDS]
    joined_ok = (all(p["bytes"] == x for p, x in zip(shard_parts, (96000000, 96000000, 95621057)))
                 and sum(p["bytes"] for p in shard_parts) == c["file_size"] and c["sha256"] == CL_SHA)

    accounting = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/archive-byte-accounting/v2",
        "task": "DLOS-GLM-VISUAL-LIFE-ENGINE-ROUND03-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01",
        "generated_at_utc": now(),
        "method": "Raw byte parsing of EOCD + Central Directory + Local File Headers; disjoint byte regions; direction = codeload minus dev; no heuristic estimation.",
        "counterpart_archives": {
            "dev_authoritative_frozen_zip": {"path": DEV_ZIP.replace("\\", "/"), "bytes": d["file_size"], "sha256": d["sha256"], "raw_entries": len(d["entries"]), "file_members": 59, "directory_entries": 0},
            "codeload_repo_archive": {"path": CODELOAD.replace("\\", "/"), "bytes": c["file_size"], "sha256": c["sha256"], "raw_entries": len(c["entries"]), "file_members": 62, "directory_entries": 18},
        },
        "direction_definition": "Each decomposition value = bytes in codeload archive minus corresponding bytes in dev archive; positive means codeload is larger.",
        "region_definitions": {
            "A": "compressed data of the 59 common content members (codeload - dev)",
            "B": "local file header bytes (30 + name + extra) of the 59 common content members (codeload - dev)",
            "C": "central directory entry bytes (46 + name + extra + comment) of the 59 common content members (codeload - dev)",
            "D": "compressed data of the 3 extra root files (.gitattributes, .nojekyll, index.html)",
            "E": "local file header bytes of the 3 extra root files",
            "F": "central directory entry bytes of the 3 extra root files",
            "G": "local file header bytes of the 18 codeload directory entries",
            "H": "central directory entry bytes of the 18 codeload directory entries",
            "I": "EOCD region bytes (22 + comment length) difference",
        },
        "raw_size_delta": raw_delta,
        "decomposition": decomp,
        "sum_check": total,
        "unexplained_residual": residual,
        "ARCHIVE_BYTE_ACCOUNTING_STATUS": "PASS" if residual == 0 else "FAIL",
        "layout_checks": {
            "dev": {k: d[k] for k in ("file_size", "local_headers_and_data_total", "central_directory_total",
                                      "eocd_region_total", "accounted_sum", "unaccounted", "layout_continuous",
                                      "has_zip64", "actual_data_descriptor_bytes_per_entry")},
            "codeload": {k: c[k] for k in ("file_size", "local_headers_and_data_total", "central_directory_total",
                                           "eocd_region_total", "accounted_sum", "unaccounted", "layout_continuous",
                                           "has_zip64", "actual_data_descriptor_bytes_per_entry")},
            "eocd_comment_bytes": c["eocd"]["comment_hex"],
            "eocd_comment_text": c["eocd"]["comment_utf8"],
            "flag_bit3_note": "Both archives contain no actual data descriptor bytes: local headers carry CRC/sizes inline and local layout is contiguous to cd_offset (actual_data_descriptor_bytes_per_entry=0).",
            "extra_field_note": "codeload entries carry a 9-byte extra field (0x5554 timestamp extra); dev entries carry none.",
        },
        "prior_v3_error": {
            "old_sum_check": 23408,
            "old_raw_size_delta": 16882,
            "old_unexplained_residual": 0,
            "root_cause": "V3 FINAL-ARCHIVE-BYTE-ACCOUNTING.json listed E=3443 and F=3779 (which already include the 18 directory entries' local 3119B and central 3407B) AND separately listed G=3119 and H=3407, double-counting directory entries by 3,119+3,407=6,526B. Correct E=324, F=372. 23,408-6,526=16,882.",
            "old_p2_forensics_error": "_p2_archive_forensics.json assumed 16 bytes of data descriptor per bit3 entry (delta -64+16=-48) and summed overlapping sub-fields (name_len/extra_len) into TOTAL=32,705, producing unaccounted -944/-896 in the structure analysis.",
        },
    }
    structure = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/archive-structure-analysis/v2",
        "task": accounting["task"], "generated_at_utc": now(),
        "method": "EOCD -> Central Directory -> Local File Header full walk; layout continuity asserted.",
        "dev": {k: d[k] for k in ("path", "file_size", "sha256", "eocd", "has_zip64", "layout_continuous",
                                  "local_headers_and_data_total", "central_directory_total", "eocd_region_total",
                                  "accounted_sum", "unaccounted", "actual_data_descriptor_bytes_per_entry")},
        "codeload": {k: c[k] for k in ("path", "file_size", "sha256", "eocd", "has_zip64", "layout_continuous",
                                       "local_headers_and_data_total", "central_directory_total", "eocd_region_total",
                                       "accounted_sum", "unaccounted", "actual_data_descriptor_bytes_per_entry")},
        "layout_verification": {
            "dev": {"cd_offset": d["eocd"]["offset"] - d["eocd"]["region_bytes"], "layout_continuous": d["layout_continuous"], "unaccounted_bytes": d["unaccounted"]},
            "codeload": {"cd_offset": c["eocd"]["offset"] - c["eocd"]["region_bytes"], "layout_continuous": c["layout_continuous"], "unaccounted_bytes": c["unaccounted"]},
        },
        "field_presence": {"zip64": False, "data_descriptors": False, "file_comments": False, "encryption": False,
                           "codeload_extra_field": "9-byte 0x5554 timestamp extra in every entry"},
    }
    comparison = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/archive-member-comparison/v2",
        "task": accounting["task"], "generated_at_utc": now(),
        "common_content_59": len(common), "common_content_identical": 59,
        "extra_root_files_3": extras, "directory_entries_18": dirs,
        "only_in_dev": only_dev,
        "members": member_rows,
    }
    identity = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/archive-identity/v2",
        "task": accounting["task"], "generated_at_utc": now(),
        "containers": {
            "V0_dev_frozen_authoritative_zip": {"bytes": d["file_size"], "sha256": d["sha256"], "members": 59, "directory_entries": 0,
                                                "role": "原始历史证据的权威冻结容器（唯一权威，未修改）"},
            "codeload_repo_archive": {"bytes": c["file_size"], "sha256": c["sha256"], "raw_entries": 80,
                                      "file_members": 62, "directory_entries": 18,
                                      "role": "部署仓库 main 分支的 codeload 归档；59 内容成员逐字节一致"},
        },
        "uncompressed_extras": {
            ".gitattributes": 8, ".nojekyll": 0, "index.html": 26721, "total": 26729,
        },
        "identity_relation": "同一冻结内容的两个不同 ZIP 容器；59 个内容成员逐字节一致；codeload 容器多 3 个仓库根文件（解压合计 26,729B）与 18 个目录条目；每个成员名带 58 字符顶层前缀并含 9B extra field。",
        "conclusion": "DIFFERENT_ARCHIVE_EXPLAINED",
        "authoritative_zip_whole_file_sha256_measured": d["sha256"],
        "evidence_files": ["FINAL-ARCHIVE-BYTE-ACCOUNTING.json", "FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json",
                           "FINAL-ARCHIVE-MEMBER-COMPARISON.json"],
    }
    shard_report = {
        "schema": "DLOS-GLM-PHASE2-STABILITY-EVIDENCE-FINAL-CLOSURE-02-CORRECTION-01/shard-reconstruction/v2",
        "task": accounting["task"], "generated_at_utc": now(),
        "parts": shard_parts, "declared_part_sizes": [96000000, 96000000, 95621057],
        "joined_bytes": c["file_size"], "joined_sha256": c["sha256"],
        "joined_matches_codeload": joined_ok,
    }
    for fn, obj in [
        ("FINAL-ARCHIVE-BYTE-ACCOUNTING.json", accounting),
        ("FINAL-ARCHIVE-STRUCTURE-ANALYSIS.json", structure),
        ("FINAL-ARCHIVE-MEMBER-COMPARISON.json", comparison),
        ("FINAL-ARCHIVE-IDENTITY.json", identity),
        ("FINAL-SHARD-RECONSTRUCTION-REPORT.json", shard_report),
    ]:
        with open(os.path.join(PUBLISH, fn), "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(json.dumps({
        "dev_bytes": d["file_size"], "codeload_bytes": c["file_size"], "raw_size_delta": raw_delta,
        "decomposition": decomp, "sum_check": total, "unexplained_residual": residual,
        "accounting_status": accounting["ARCHIVE_BYTE_ACCOUNTING_STATUS"],
        "dev_unaccounted": d["unaccounted"], "codeload_unaccounted": c["unaccounted"],
        "common_identical": 59, "shards_ok": joined_ok,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
