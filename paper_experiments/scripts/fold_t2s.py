#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Traditional-to-Simplified folding (pre-scoring step).

Why it is needed: Grok-4.7 answers with traditional characters on E0/E1,
while the scoring function analyze.han() keeps only Han characters in
U+4E00–9FFF and then computes edit distance against the simplified ground
truth, so correct traditional answers get graded as wrong (false
negatives). The E0=96.5% and E1=98.1% figures in paper Table 2 and in the
abstract are post-folding numbers; without folding they are 95.9% and 97.8%.

This script folds with macOS Foundation's
stringByApplyingTransformReverse('Traditional-Simplified'), matching the
paper. On non-macOS systems, switch to opencc or any equivalent T→S mapping
instead, noting that results may differ on individual characters.

Usage:
    python3 fold_t2s.py <in.json> <out.json>     # both input and output are arrays of strings
"""
import json, subprocess, sys, os, tempfile

JS = r"""
ObjC.import('Foundation');
function readFile(p){ var s = $.NSString.stringWithContentsOfFileEncodingError(p, $.NSUTF8StringEncoding, null); return ObjC.unwrap(s); }
function writeFile(p, str){ $(str).writeToFileAtomicallyEncodingError(p, true, $.NSUTF8StringEncoding, null); }
var inp = JSON.parse(readFile('%s'));
var out = inp.map(function(s){
  if (!s) return s;
  return ObjC.unwrap($(s).stringByApplyingTransformReverse('Traditional-Simplified', false));
});
writeFile('%s', JSON.stringify(out));
"""

def fold(strings):
    d = tempfile.mkdtemp()
    i, o, j = (os.path.join(d, n) for n in ("in.json", "out.json", "t.js"))
    json.dump(strings, open(i, "w", encoding="utf-8"), ensure_ascii=False)
    open(j, "w", encoding="utf-8").write(JS % (i, o))
    subprocess.run(["osascript", "-l", "JavaScript", j], check=True)
    return json.load(open(o, encoding="utf-8"))

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    src = json.load(open(sys.argv[1], encoding="utf-8"))
    json.dump(fold(src), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
    print(f"folded {len(src)} strings -> {sys.argv[2]}")
