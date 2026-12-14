# Trade-Algoritham


# Part 1: Checking "Legit Momentum" BEFORE 11:30 AM (`evaluate_legit_momentum`)

The code scans windows of 5 to 20 candles ending at **11:15 AM** (right before the Hammer). Suppose across the **5 candles** from 10:00 AM to 11:15 AM, RELIANCE dropped cleanly from **₹1,020 to ₹1,000** (`1020 → 1016 → 1011 → 1007 → 1003 → 1000`) with average volume of **1,50,000 shares**:

- **1. Percentage Move (`>= 1.0%`):** Dropped ₹20 from ₹1,020 = **-1.96%** → **PASS**
- **2. ATR Stretch (`>= 2.2x`):** ₹20 drop ÷ ₹4 normal candle = **5.0x ATR** → **PASS**
- **3. Smoothness / Efficiency (`>= 0.55`):** Net drop is ₹20, and the sum of each candle's step ($4+5+4+4+3$) is ₹20. Smoothness = $20 ÷ 20 = \mathbf{1.00}$ (pure straight drop; if it had zigzagged wildly for ₹50 of total movement to drop ₹20, $20 ÷ 50 = 0.40$ would **FAIL**) → **PASS**
- **4. Candle Majority (`>= 60%`):** All 5 candles were red = **100%** → **PASS**
- **5. No One-Candle Spike (`<= 55%`) & At Bottom:** The biggest single drop was ₹5 ($5 ÷ 20 = \mathbf{25\%}$), and 11:15 AM closed right at the ₹1,000 bottom → **PASS**
- **6. Volume Fuel (`>= 1.15x`):** $1,50,000 ÷ 1,00,000 = \mathbf{1.50x}$ normal volume → **PASS**

Because every check passed, this row gets **`Is_Legit_Momentum = True`** along with its exact numbers (`Mom_Pct = -1.96`, `Mom_ATR_Stretch = 5.0`, `Mom_Efficiency = 1.0`, `Mom_Rel_Vol = 1.5`).

---

# Part 2: Creating the "Future Answer Key" AFTER 11:30 AM (`add_future_labels`)

Because this 11:30 AM Hammer happened in historical data, Python looks ahead at the **next 10 candles** (11:45 AM to 2:00 PM) to see what actually happened after the ₹1,000 close:

### 1. Measure the Next 10 Candles' High & Low

- Highest price reached (`future_high`) = **₹1,008** (+₹8 above ₹1,000 → **`Future_Max_Up_Pct = +0.80%`**)
- Lowest price reached (`future_low`) = **₹998** (-₹2 below ₹1,000 → **`Future_Max_Down_Pct = -0.20%`**)

### 2. Convert Into Normal Candle Units (`ATR_14 = ₹4`)

- **Upside reach (`up_atr`):** +₹8 ÷ ₹4 = **2.0x ATR**
- **Downside reach (`down_atr`):** -₹2 ÷ ₹4 = **0.5x ATR**

### 3. Grade the Trade (`Win = 1` vs `Loss = 0`)

- The rule for a bullish win is **`up_atr >= 1.5` AND `up_atr > down_atr`** (price must rally at least $1.5\times$ a normal candle *and* move further up than down).
- Here, `2.0 >= 1.5` and `2.0 > 0.5`, so **`Target_Bull_Win = 1` (WIN)**.
- *(If RELIANCE had instead dropped to ₹990 first, `down_atr` would be `2.5x`, marking **`Target_Bull_Win = 0` (LOSS)**).*