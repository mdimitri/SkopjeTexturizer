from record2 import *
import time
while True:
    for f in sorted((base/"batches").glob("*.txt")):
        for i,note in enumerate(f.read_text(encoding="utf-8-sig").strip().splitlines(),int(f.stem)):
            if not (out/("%03d.md"%i)).exists():
                entry(i,note)
                print("Updated",i,flush=True)
    if len(list(out.glob("*.md")))==194:break
    time.sleep(2)
