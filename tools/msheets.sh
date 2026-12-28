# contact sheets of the redrawn manual pages, 8 per sheet: work/build/img/m_NN.png
cd "$(dirname "$0")/.."; for k in $(seq 0 19); do (py -3.11 tools/pages_check.py work/build/img/m_$(printf %02d $k).png 2 $(for i in 0 1 2 3 4 5 6 7; do n=$((0x601+k*8+i)); [ $n -le $((0x69c)) ] && printf '%04x ' $n; done)) & done; wait
