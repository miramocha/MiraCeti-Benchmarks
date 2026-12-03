#!/bin/sh
# Every test of the describe bench, rerun on qwen3.5-4b. The scripts here are the gemma copies; the qwen copies differ only
# in the model id and the output folder (describe-qwen/ in place of describe/).
S=${1:?usage: run_all.sh <root holding stage-shots*/ and describe-qwen/>}
cd $S/describe-qwen
set -x
python nopins.py $S/stage-shots
python sheet_test.py $S
python selfid.py $S
python match.py $S
python match_short.py $S
python fp_sheet_test.py $S
python crowd_test.py $S
python sides_test.py $S
python note_test.py $S
python flip_test.py $S
python mirror_test.py $S
python picsides_test.py $S
python think_test.py $S
python json_test.py $S && python json_nophoto.py
python schema_test.py $S
python match_test.py $S enum
python match_test.py $S bool
python match_test.py $S bool 0
python pronoun_test.py $S
echo ALL DONE
