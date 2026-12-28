O=/home/kevums/.cache/openmw-ps3/claude-v536/host-swizzle
head -4 $O/old.txt; grep "xy vector" $O/old.txt | head -3; tail -1 $O/old.txt | cut -c1-200; diff $O/old.txt $O/new.txt | head -20; cut -d' ' -f3 $O/old.txt | sort | uniq -c | sort -rn | head -12; grep -h -o "error .*" $O/old.txt | sed 's/ = .*//' | sort | uniq -c | sort -rn | cut -c1-200 | head -14
