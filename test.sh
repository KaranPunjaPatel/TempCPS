#!/bin/bash

CSV_FILE="benchmark_results.csv"

# 1. Create the CSV file and write the header row
echo "World_ID,Heuristic,Success,Collided,Timeout,Time_Taken(s),Nav_Metric" > $CSV_FILE

# 2. Loop through both heuristics
for mode in "orig" "new" ; do
    echo "========================================="
    echo " RUNNING BENCHMARK: HEURISTIC = $mode"
    echo "========================================="

    # 3. Test 10 worlds instead of 50 (indices: 0, 6, 12... 54)
    for i in {0..9} ; do
        n=`expr $i \* 6` 
        
        # 4. Run 3 tests per world instead of 10
        for j in {1..3} ; do            
            echo "Testing World $n | Run $j/3 | Mode: $mode"
            # Pass the heuristic and output file arguments to run.py
            python3 run.py --world_idx $n --heuristic $mode --out $CSV_FILE
            
            sleep 3
        done
    done

done