# Waits until the queue has moved on by one job or a problem line appears, at most $2 seconds. Usage: wait_case.sh <task output file> <seconds>
n0=$(grep -c " END \|QUEUE\|not started\|killed" "$1"); e=$((SECONDS+$2))
while [ $SECONDS -lt $e ] && [ "$(grep -c " END \|QUEUE\|not started\|killed" "$1")" = "$n0" ]; do sleep 5; done
date +%H:%M; grep " ok=\| END \|START\|QUEUE\|not started\|under\|killed" "$1" | tail -4; wc -l < workbench/queue.txt
