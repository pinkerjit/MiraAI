#!/usr/bin/env python3
"""Prepare licensed Meitei source data as JSON batches for Mira AI's admin importer.

After accepting Hugging Face dataset access conditions and logging in:
  huggingface-cli login
  python scripts/prepare_meitei_datasets.py --output-dir data/imported

The UKC lexicon is CC BY-NC-SA 4.0 and is exported separately. Do not use
that file in commercial distributions without separate permission.
"""
from __future__ import annotations
import argparse, json, re, urllib.request, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

HF_REPO = "DayanandaThokchom/english-TO-meitei-mayek"
UKC_URL = "https://datascientiafoundation.github.io/LiveLanguage/resources/16f09a4b-dbe9-42b2-b8f4-0222cca76239/output-mni.zip"
HF_LICENSE = "MIT"
UKC_LICENSE = "CC BY-NC-SA 4.0"

def lname(tag):
    return tag.rsplit("}", 1)[-1].lower().replace("_", "").replace("-", "")

def node_text(node):
    vals=[]
    for child in node.iter():
        if child.text and child.text.strip(): vals.append(child.text.strip())
        v=child.attrib.get("val") or child.attrib.get("value")
        if v: vals.append(v.strip())
    return " ".join(dict.fromkeys(vals)).strip()

def extract_ukc_words(xml_path, limit):
    root=ET.parse(xml_path).getroot()
    rows=[]; seen=set()
    for entry in root.iter():
        if lname(entry.tag) not in {"lexicalentry","lexicalunit"}: continue
        lemma=""
        for node in entry.iter():
            if lname(node.tag) in {"lemma","writtenform","formrepresentation"}:
                lemma=node_text(node)
                if lemma: break
        if not lemma: continue
        defs=[]
        for sense in [n for n in entry.iter() if lname(n.tag)=="sense"]:
            for node in sense.iter():
                if lname(node.tag) in {"definition","gloss","paraphrase"}:
                    val=node_text(node)
                    if val: defs.append(val)
        meaning=" | ".join(dict.fromkeys(defs))
        key=(lemma.casefold(),meaning.casefold())
        if key in seen: continue
        seen.add(key)
        rows.append({"entry_type":"word","meitei_text":lemma,
          "english_text":meaning or "[Meaning requires native-speaker/editor review]",
          "transliteration":"","script":"As supplied by UKC source","category":"lexicon",
          "source":"Manipuri UKC Lexicon (DataScientia Foundation; provenance listed by source)",
          "license":UKC_LICENSE,"review_status":"unreviewed",
          "notes":"Imported from LMF XML. Verify lemma, language/script and English gloss. Non-commercial ShareAlike terms apply."})
        if len(rows)>=limit: break
    return rows

def load_hf_pairs(limit):
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit("Install optional dependency: pip install datasets") from exc
    try:
        ds=load_dataset(HF_REPO,split="train",token=True)
    except Exception as exc:
        raise SystemExit("Hugging Face access failed. Sign in with huggingface-cli login, open the dataset page, accept its access/contact-sharing conditions, then retry. Original error: "+str(exc)) from exc
    buckets={"phrase":[],"sentence":[]}; seen={"phrase":set(),"sentence":set()}
    for row in ds:
        en=str(row.get("english","")).strip(); mm=str(row.get("meitei_mayek","")).strip()
        if not en or not mm: continue
        kind="phrase" if len(re.findall(r"\w+",en,flags=re.UNICODE))<=4 else "sentence"
        key=(en.casefold(),mm)
        if key in seen[kind]: continue
        seen[kind].add(key)
        buckets[kind].append({"entry_type":kind,"meitei_text":mm,"english_text":en,
          "transliteration":"","script":"Meitei Mayek","category":"translation / daily language",
          "source":"Hugging Face: "+HF_REPO,"license":HF_LICENSE,"review_status":"unreviewed",
          "notes":"Parallel-corpus item. Phrase/sentence class is a length-based heuristic; verify with fluent speakers."})
        if all(len(buckets[k])>=limit for k in buckets): break
    for kind in buckets:
        if len(buckets[kind])<limit:
            raise SystemExit("Only "+str(len(buckets[kind]))+" unique "+kind+" items found; need "+str(limit)+". No entries were fabricated.")
    return buckets["phrase"][:limit],buckets["sentence"][:limit]

def write_json(path,rows):
    path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(str(path)+": "+format(len(rows),",")+" entries")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",default="data/imported")
    p.add_argument("--limit",type=int,default=10000)
    p.add_argument("--ukc-zip",help="Use a previously downloaded UKC ZIP")
    p.add_argument("--skip-ukc",action="store_true")
    args=p.parse_args()
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    phrases,sentences=load_hf_pairs(args.limit)
    write_json(out/"meitei_phrases_mit.json",phrases)
    write_json(out/"meitei_sentences_mit.json",sentences)
    if not args.skip_ukc:
        zpath=Path(args.ukc_zip) if args.ukc_zip else out/"ukc-manipuri-lexicon.zip"
        if not args.ukc_zip:
            print("Downloading UKC lexicon from "+UKC_URL)
            urllib.request.urlretrieve(UKC_URL,zpath)
        with zipfile.ZipFile(zpath) as archive:
            names=[n for n in archive.namelist() if n.lower().endswith(".xml")]
            if not names: raise SystemExit("UKC ZIP contains no XML file; inspect archive manually.")
            xmlpath=out/"ukc-manipuri-lexicon.xml"
            xmlpath.write_bytes(archive.read(names[0]))
        words=extract_ukc_words(xmlpath,args.limit)
        if len(words)<args.limit:
            raise SystemExit("UKC parser extracted "+str(len(words))+" words, below target; inspect XML before import.")
        write_json(out/"meitei_words_ukc_noncommercial.json",words[:args.limit])
        print("WARNING: word dataset is CC BY-NC-SA 4.0; do not use commercially without permission.")

if __name__=="__main__": main()
