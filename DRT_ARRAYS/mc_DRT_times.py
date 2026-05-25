import csv
import sys
import os

# --- Path Configurations ---
input_file = '/data/project/tsmc65/users/schiffe/ws/GC_eDRAM/3T_mc/maestro/documents/ExplorerRun.32768.csv'
output_all = 'all_times_hex.txt'
output_worst_indices = 'worst_iterations_hex.txt'

# Target directory path
target_dir = '/data/project/tsmc65/users/schiffe/ws/Final_Project/DRT_ARRAYS/'
output_row_array = os.path.join(target_dir, 'row_drt_array.txt')

# List to hold all raw single-cell simulation tokens chronologically
raw_simulations = []

try:
    with open(input_file, 'r') as f:
        reader = csv.reader(f)
        header = next(reader)  # Skip the CSV header row
        
        last_valid_time = None
        
        for row in reader:
            # Ensure the row contains data elements
            if len(row) >= 3:
                try:
                    # Column 0 is the Point ID (Simulation iteration index)
                    point_index = int(row[0])
                    
                    # The DRT time string is always located at the last index due to empty columns
                    time_str = row[-1].strip()
                    
                    if not time_str:  # Fallback if the last element is empty
                        raise ValueError
                        
                    seconds = float(time_str)
                    last_valid_time = seconds
                except (ValueError, TypeError, IndexError):
                    # Fallback to the last valid time if a simulation point failed
                    seconds = last_valid_time if last_valid_time is not None else 0.0
                    try:
                        point_index = int(row[0])
                    except:
                        continue
                
                raw_simulations.append({'index': point_index, 'time': seconds})

    # Validate that enough samples exist to build a 512 rows x 64 columns matrix (32,768 cells)
    total_samples = len(raw_simulations)
    print("--- Step 1: Parsing Raw Simulation Data ---")
    print(f"Total single-cell simulation points parsed: {total_samples}")
    
    if total_samples < 32768:
        print(f"Warning: 32,768 samples required for a full matrix, found only {total_samples}. Processing with available data.")
    if total_samples == 0:
        print("Error: No data parsed. Check the input file path and format.")
        sys.exit()

    # Step 2: Row-Level Characterization (Grouping every 64 consecutive cells into a row)
    rows_data = []
    num_rows = total_samples // 64
    
    for row_idx in range(num_rows):
        start_cell = row_idx * 64
        end_cell = start_cell + 64
        current_block = raw_simulations[start_cell:end_cell]
        
        # Row DRT is bounded by its weakest cell (minimum retention time in seconds)
        worst_cell_in_row = min(current_block, key=lambda x: x['time'])
        
        rows_data.append({
            'row_index': row_idx,
            'time': worst_cell_in_row['time'],
            'origin_point_index': worst_cell_in_row['index']
        })

    print(f"\n--- Step 2: Row-Level Characterization Complete ---")
    print(f"Total array rows generated: {len(rows_data)} rows (64-bit per row)")

    # Ensure the target directory exists before writing to prevent file path errors
    os.makedirs(target_dir, exist_ok=True)

    # Step 3: Sort the rows from worst (lowest time) to best (highest time)
    sorted_rows = sorted(rows_data, key=lambda x: x['time'])

    # --- CHANGED: Write the SORTED 512 row DRT array to the specific target directory ---
    with open(output_row_array, 'w') as f_row:
        for idx, r in enumerate(sorted_rows):
            f_row.write(f"Rank {idx+1} (Orig Row {r['row_index']}): {r['time']:.2e} s\n")

    # Extract critical target points from the sorted array
    val_worst = sorted_rows[0]['time']
    val_2nd_worst = sorted_rows[1]['time'] if len(sorted_rows) > 1 else sorted_rows[-1]['time']

    # Calculate exact indices based on a standard 512-row array:
    # 1/32 ratio = 16 redundancy rows -> Next worst row is at index 16
    val_1_32 = sorted_rows[16]['time'] if len(sorted_rows) > 16 else sorted_rows[-1]['time']
    # 1/24 ratio = 21.33 rows -> Rounded to 21 redundancy rows -> Next worst row is at index 21
    val_1_24 = sorted_rows[21]['time'] if len(sorted_rows) > 21 else sorted_rows[-1]['time']
    # 1/16 ratio = 32 redundancy rows -> Next worst row is at index 32
    val_1_16 = sorted_rows[32]['time'] if len(sorted_rows) > 32 else sorted_rows[-1]['time']
    # 1/8 ratio = 64 redundancy rows -> Next worst row is at index 64
    val_1_8  = sorted_rows[64]['time'] if len(sorted_rows) > 64 else sorted_rows[-1]['time']

    print(f"\n--- Row-Level DRT Analysis Results (Actual Simulation Times) ---")
    print(f"Worst Row (Base Case DRT):           {val_worst * 1e6:.2f} us  ({val_worst:.2e} s)")
    print(f"2nd Worst Row (Single Row Remapped): {val_2nd_worst * 1e6:.2f} us  ({val_2nd_worst:.2e} s)")
    print(f"DRT for 1/32 Ratio (16 backup rows): {val_1_32 * 1e6:.2f} us  ({val_1_32:.2e} s)")
    print(f"DRT for 1/24 Ratio (21 backup rows): {val_1_24 * 1e6:.2f} us  ({val_1_24:.2e} s)")
    print(f"DRT for 1/16 Ratio (32 backup rows): {val_1_16 * 1e6:.2f} us  ({val_1_16:.2e} s)")
    print(f"DRT for 1/8 Ratio  (64 backup rows): {val_1_8 * 1e6:.2f} us  ({val_1_8:.2e} s)")

    # Step 4: Save all formatted row times in Hex
    with open(output_all, 'w') as f_all:
        for r in rows_data:
            us_int = int(round(r['time'] * 1e6))
            hex_val = hex(us_int).split('x')[-1].upper()
            f_all.write(f"{hex_val}\n")

    # Step 5: Save the original Point indices of cells that caused row failures
    with open(output_worst_indices, 'w') as f_indices:
        for r in sorted_rows[:64]:
            hex_idx = hex(r['origin_point_index']).split('x')[-1].upper()
            f_indices.write(f"{hex_idx}\n")

    print(f"\nAll files saved successfully:")
    print(f"  -> FIXED & SORTED PATH: {output_row_array}")
    print(f"  - {output_all} (Hex formatted microsecond values)")
    print(f"  - {output_worst_indices} (Worst failure source indices)")

except FileNotFoundError:
    print(f"Error: Input file not found at path: {input_file}")
except Exception as e:
    print(f"Unexpected Error occurred: {e}")