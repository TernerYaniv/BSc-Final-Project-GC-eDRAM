import math

def analyze_double_lut_system_area():
    # --- קבועי שטח בסיסיים בטכנולוגיית 3T (ביחידות של um^2) ---
    cell_sram = 1.18
    cell_3t   = 0.55
    mux_2_1   = 7.4
    mem_element = 9.06  # ביטים לשמירת כתובות ב-LUT (FF)
    
    # רכיבים היקפיים קבועים לבנק פיזי של 512 שורות
    decoders_512 = 12800
    sa_512       = 810
    drivers_512  = 531
    single_bank_peripherals = decoders_512 + sa_512 + drivers_512  # 14,141 um^2
    
    # הגדרות הזיכרון: (שם, סך כל התאים, מספר שורות פעילות, מספר בנקים, ביטי כתובת שורה)
    target_sizes = [
        ("4K (4,096 cells)",   4096,  64,   1, 9), 
        ("8K (8,192 cells)",   8192,  128,  1, 9), 
        ("16K (16,384 cells)", 16384, 256,  1, 9), 
        ("32K (32,768 cells)", 32768, 512,  1, 9), 
        ("64K (65,536 cells)", 65536, 1024, 2, 10) # 9 ביטי שורה + 1 ביט בנק
    ]
    
    # יחסי גודל ה-SRAM הצידי המבוקשים
    sram_ratios = [
        ("1/32", 1.0/32.0),
        ("1/16", 1.0/16.0),
        ("1/8",  1.0/8.0)
    ]
    
    num_cols = 64
    
    print("=" * 115)
    print(f"{'Configuration':<18} | {'Base GC (um^2)':<15} | {'Ratio':<5} | {'SRAM Bank (um^2)':<17} | {'2x LUT (um^2)':<14} | {'Total Sys (um^2)':<16} | {'Savings vs SRAM':<15}")
    print("=" * 115)
    
    for name, total_cells, active_rows, num_banks, row_address_bits in target_sizes:
        # 1. שטח בנק SRAM מלא ומקביל באותו נפח (לצורך השוואת חיסכון)
        equivalent_full_sram = round((cell_sram * total_cells) * 1.5)
        
        # 2. שטח ה-eDRAM הראשי והנקי
        matrix_area_um2 = cell_3t * total_cells
        peripherals_area_um2 = single_bank_peripherals * num_banks
        gcdram_clean_area = round(matrix_area_um2 + peripherals_area_um2)
        
        print(f"{name:<18} | {gcdram_clean_area:<15,} | --    | {'-':<17} | {'-':<14} | {gcdram_clean_area:<16,} | -")
        
        for ratio_str, ratio_val in sram_ratios:
            # חישוב מספר שורות הגיבוי ב-SRAM הצידי (מעגלים למעלה לשורה שלמה)
            sram_rows = math.ceil(active_rows * ratio_val)
            
            # שטח בנק ה-SRAM המשני (שורות גיבוי * 64 עמודות * שטח תא * מקדם תקורת בנק 1.5)
            small_sram_area = round((cell_sram * sram_rows * num_cols) * 1.5)
            
            # חישוב שטח LUT בודד (מספר שורות הגיבוי * ביטים לכתובת שורה * רכיבי לוגיקה)
            single_lut_mem = mem_element * row_address_bits * sram_rows
            single_lut_comp = mux_2_1 * row_address_bits * sram_rows
            single_lut_area = single_lut_mem + single_lut_comp
            
            # שטח שני מערכי LUT (קריאה + כתיבה)
            double_lut_area = round(single_lut_area * 2)
            
            # סך הכל שטח המערכת הכולל (GC + Side SRAM + 2x LUT)
            total_system_area = gcdram_clean_area + small_sram_area + double_lut_area
            
            # חישוב חיסכון יחסי לעומת ארכיטקטורה שכולה עשויה מ-SRAM באותו נפח
            savings_vs_sram = 100 * (1 - total_system_area / equivalent_full_sram)
            
            print(f"{'':<18} | {'':<15} | {ratio_str:<5} | {small_sram_area:<17,} | {double_lut_area:<14,} | {total_system_area:<16,} | {savings_vs_sram:.1f}%")
        print("-" * 115)

if __name__ == "__main__":
    analyze_double_lut_system_area()