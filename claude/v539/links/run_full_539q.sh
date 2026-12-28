# The second step of run_full_539.sh again (22 December, 23:2x): the first try stopped at a number in the allocator's size table that looks
# like an address of the function table. claude/v539/opd knows it. full539p, the plain twin, is the one made at 22:50.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
[ -f $L/full539p.ok ] || { echo "no plain twin"; exit 1; }
U=$(sed -n 's/^U="\(.*\)"$/\1/p' claude/v539/links/run_full_539.sh)
[ $(echo $U | wc -w) = 27 ] || { echo "unexpected units: $(echo $U | wc -w)"; exit 1; }
python3 -B claude/v539/opd/link_opd.py full539q full539p $U > $L/link-full539q-2.log 2>&1; b=$?
tail -n 13 $L/link-full539q-2.log | cut -c1-400; echo "full539q rc=$b"; [ $b = 0 ] && touch $L/full539q.ok; exit $b
