from pathsim.blocks import Block
import numpy as np
import pandas as pd
# =========================
#  weatherSource
# =========================
class 気象情報(Block):
    """
```text
Reads an arbitrary weather CSV file, extracts the data within the specified start_date–end_date range,
and outputs the corresponding weather values by converting the simulation time t into a day index.
- Solver-independent (table-based implementation)
  -> Overrides update(t) and returns cached values for the same day
     (weather data is updated only once per day).
- Supports arbitrary start and end dates (harvest date)
  start_date : the first available data date on or after the specified date.
  end_date   : the last available data date on or before the specified date.
- After the end date is reached, the output is clamped to the final day's values
  and continues to return them indefinitely (useful for keeping weather conditions
  fixed after the harvest date).
```
    """
    category = "Agri-block"
    label = "気象情報"
    def __init__(
        self,
        filepath: str = "met_data_2021s.csv",
        start_date: str = "2021-05-01",
        end_date: str = "2021-09-30",
        # CSV filesettings
        header: int = 1,
        encoding: str = "utf-8-sig",
        date_column: str = "Date",
        tmean_column: str = "Tmean",
        rad_column: str = "SolarRad",
        # time→date transform
        time_unit_days: float = 1.0,
        # Behavior After the End Date
        clamp_after_end: bool = True,
    ):
        super().__init__()
        self._n_in_max = 0
        self._n_out_max = 2  # Tmean, Rad
        self.time_unit_days = float(time_unit_days)
        self.clamp_after_end = bool(clamp_after_end)

        # ---------- loading# a  CSV file ----------
        df = pd.read_csv(filepath, header=header, encoding=encoding, engine="python")
        df.columns = df.columns.astype(str).str.strip().str.replace("\ufeff", "", regex=False)

        # Handling variations in column names
        rename_map = {
            "Tmean(℃)": "Tmean", "Tmean(°C)": "Tmean",
            "SolarRad(MJ/m2/day)": "SolarRad",
            "SolarRad(MJ/㎡/day)": "SolarRad",
            "Rad": "SolarRad",
        }
        df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

        # Maps user-specified column names to the internal standard column names.
        # If the specified column does not exist, search for a matching column from common candidates.
        def pick_col(cand):
            for c in cand:
                if c in df.columns:
                    return c
            raise ValueError("Column not found.Column candidates={cand}, columns={df.columns.tolist()}")

        date_col = pick_col([date_column, "Date", "date"])
        tmean_col = pick_col([tmean_column, "Tmean"])
        rad_col  = pick_col([rad_column, "SolarRad", "Rad"])

        # Date Parsing
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        if df[date_col].isna().all():
            raise ValueError(f"{date_col} is failed to parse as a date. Please check the format of the date column.")

        # Numerical substitution
        df[tmean_col] = pd.to_numeric(df[tmean_col], errors="coerce")
        df[rad_col]  = pd.to_numeric(df[rad_col], errors="coerce")

        # ---------- Extract Period (Using "Next/Previous" Approach) ----------
        sd = pd.to_datetime(start_date, errors="coerce")
        ed = pd.to_datetime(end_date, errors="coerce")
        if pd.isna(sd) or pd.isna(ed):
            raise ValueError(f"start_date/end_date is failed to parse.: {start_date}, {end_date}")
        dates = df[date_col].to_numpy()

        start_candidates = np.flatnonzero(dates >= sd.to_datetime64())
        end_candidates   = np.flatnonzero(dates <= ed.to_datetime64())
        if start_candidates.size == 0:
            raise ValueError(f"start_date={start_date} is out of the data range.")
        if end_candidates.size == 0:
            raise ValueError(f"end_date={end_date} is out of the data range.")

        pos_start = int(start_candidates[0])
        pos_end   = int(end_candidates[-1])
        if pos_end < pos_start:
            raise ValueError(f"the period is invalid（start_date > end_date）: {start_date} .. {end_date}")

        df = df.iloc[pos_start:pos_end + 1].reset_index(drop=True)

        # ---------- table ----------
        self._Tmean = df[tmean_col].astype(float).to_numpy()
        self._Rad  = df[rad_col].astype(float).to_numpy()
        self._n = len(df)

        # cache（Prevention of Reloading the Same Date）
        self._current_day = None
        self._cache = np.zeros(3, dtype=float)

    # Block.reset() is called to initialize inputs/outputs (PathSim standard)
    def reset(self):
        super().reset()
        self._current_day = None
        self._cache[:] = 0.0

    # Notice：stateless block call update(t), so we use "t"
    def update(self, t):
        # t → day（Handles floating-point variations）
        if self.time_unit_days <= 0:
            day = int(round(t))
        else:
            day = int(round(float(t) / self.time_unit_days))

        if day < 0:
            day = 0
        if day >= self._n:
            if self.clamp_after_end:
                day = self._n - 1
            else:
                # Configure the post-completion values ​​at this line.
                day = self._n - 1

        # Do not recalculate if the date is the same.
        if self._current_day == day:
            self.outputs.update_from_array(self._cache)
            return 0.0

        self._cache = np.array([self._Tmean[day], self._Rad[day]], dtype=float)
        self._current_day = day
        self.outputs.update_from_array(self._cache)
        return 0.0

    @classmethod
    def info(cls):
        # List the parameters to be displayed on the input screen of pathview.
        return {
            "type": cls.__name__,
            "description": "Weather source (CSV + start/end date, solver-independent table)",
            "input_port_labels": {},
            "output_port_labels": {"Tmean": 0, "Rad": 1},
            "parameters": {
                "filepath": "met_data_2021s.csv",
                "start_date": "2021-05-01",
                "end_date": "2021-09-30",
                "header": 1,
                "encoding": "utf-8-sig",
                "time_unit_days": 1.0,
                "clamp_after_end": True,
            },
        }


# =========================
# GDD_DVS
# =========================

class 気温ステージ(Block):
    category = "Agri-block"
    label = "気象ステージ"
    def __init__(self, Tbase=10.0, Tmax_cap=35.0, GDD1=1000.0, GDD2=800.0):
        super().__init__()
        self._n_in_max = 1
        self._n_out_max = 3
        self.Tbase = float(Tbase)
        self.Tmax_cap = float(Tmax_cap)
        self.GDD1 = float(GDD1)
        self.GDD2 = float(GDD2)
        self._last_day = None
        self._cum = 0.0
        self._cache = np.zeros(3, dtype=float)
        # Reset DVS
        self._dvs_prev = 0.0

    def reset(self):
        super().reset()
        self._last_day = None
        self._cum = 0.0
        self._dvs_prev = 0.0
        self._cache[:] = 0.0

    def update(self, t):

        u = self.inputs.to_array()
        Tmean = float(u[0])
        day = int(np.floor(t + 1e-9))

        #If it is the same day, the cached value is returned.
        if self._last_day == day:
            self.outputs.update_from_array(self._cache)
            return 0.0

        Tmean = min(Tmean, self.Tmax_cap)
        gdd = max(0.0, Tmean - self.Tbase)

        if self._last_day is None:
            self._cum = gdd
        elif day > self._last_day:
            self._cum += gdd

        # --- DVS ---
        if self._cum < self.GDD1:
            dvs = self._cum / self.GDD1
        else:
            dvs = 1.0 + (self._cum - self.GDD1) / self.GDD2
        # --- DVS ---
        ddvs = dvs - self._dvs_prev
        # Avoiding errors with negative numbers
        if ddvs < 0.0:
            ddvs = 0.0

        # Data update
        self._dvs_prev = dvs
        self._cache = np.array([dvs, ddvs, self._cum], dtype=float)
        self._last_day = day
        self.outputs.update_from_array(self._cache)
        return 0.0

    @classmethod
    def info(cls):
        return {
            "type": cls.__name__,
            "description": "GDD and DVS (table-based, solver-independent)",
            "input_port_labels": {"Tmean": 0},
            "output_port_labels": {"DVS": 0, "dDVS": 1, "GDD": 2},
            "parameters": {"Tbase": 10.0, "Tmax_cap": 35.0, "GDD1": 1000.0, "GDD2": 800.0},
        }

          
# =========================
# LAI
# =========================
class 葉面積指数(Block):
    category = "Agri-block"
    label = "葉面積指数(LAI)"

    def __init__(self, LAI_max=5.0, a=10.0, b=0.6, rsen=0.5):
        super().__init__()
        self._n_in_max = 2   # ★ DVS と ΔDVS
        self._n_out_max = 1

        self.LAI_max = float(LAI_max)
        self.a = float(a)
        self.b = float(b)
        self.rsen = float(rsen)
        self.lai_prev = 0.0   # ★ Keep status

        def _op(u, t=0.0):
            dvs = float(u[0])
            ddvs = max(0.0, float(u[1]))

            # --- Growth stage ---
            if dvs < 1.0:
                lai = self.LAI_max / (1.0 + np.exp(-self.a * (dvs - self.b)))

            # --- Mature stage ---
            elif dvs < 2.0:
                lai = self.lai_prev * np.exp(-self.rsen * ddvs)
            else :
                lai = 0
            # Avoiding errors with negative numbers
            lai = max(0.0, min(self.LAI_max, lai))

            self.lai_prev = lai

            return float(lai)

        def _reset():
            self.lai_prev = 0.0
        
        _op.reset = _reset
        self.op_alg = _op

    @classmethod
    def info(cls):
        return {
            "type": cls.__name__,
            "description": "LAI with growth + senescence (ΔDVS-based)",
            "input_port_labels": {
                "DVS": 0,
                "dDVS": 1
            },
            "output_port_labels": {
                "LAI": 0
            },
            "parameters": {
                "LAI_max": 5.0,
                "a": 10.0,
                "b": 0.6,
                "rsen": 0.5
            }
        }




# =========================
# APAR
# =========================
class 有効放射(Block):
    """
    APAR Calculation block

    Model:
        fIPAR = 1 - exp(-k × LAI)
        APAR  = PARfrac × SolarRad × fIPAR

    ※ PARfrac = 0.48（Global solar radiation → PAR transform）
    """

    category = "Agri-block"
    label = "有効放射"

    def __init__(self, k=0.6, PARfrac=0.48):
        super().__init__()
        self._n_in_max = 3
        self._n_out_max = 2
        self.k = float(k)
        self.PARfrac = float(PARfrac)

        def _op(u, t=0.0):
            lai = max(0.0, float(u[0]))
            rad = max(0.0, float(u[1]))
            if len(u) < 3 or u[2] is None or np.isnan(u[2]):
                Coef = 1.0
            else:
                Coef = float(u[2]) 
            
            # --- Light absorption rate
            fipar = 1.0 - np.exp(-self.k * lai)

            # --- Conversion to apar
            apar = self.PARfrac * rad * fipar * Coef

            return np.array([apar, fipar], dtype=float)

        _op.reset = lambda: None
        self.op_alg = _op

    @classmethod
    def info(cls):
        return {
            "type": cls.__name__,
            "description": "APAR from LAI and Solar radiation (with PAR conversion)",
            "input_port_labels": {
                "LAI": 0,
                "SolarRad": 1,
                "Coef": 2
            },
            "output_port_labels": {
                "APAR": 0,
                "fIPAR": 1                               
            },
            "parameters": {
                "k": 0.6,
                "PARfrac": 0.48
            }
        }

# =========================
# Sim_Yield
# =========================
class 収量(Block):
    category = "Agri-block"
    label = "収量"
    def __init__(self, HI_max=0.5, kHI=15.0, dHI=1.4, Epar=3.5 ):
        super().__init__()
        self._n_in_max = 2
        self._n_out_max = 2
        self._cache = np.zeros(2)
        self.HI_max = float(HI_max)
        self.kHI = float(kHI)
        self.dHI = float(dHI)
        self.Epar = float(Epar) 
        self._current_day = -1
        self._B = 0.0
    def reset(self):
        super().reset()
        self._current_day = -1
        self._B = 0.0
        self._cache[:] = 0.0
    def update(self, t):
        dvs = float(self.inputs.to_array()[0])
        apar = float(self.inputs.to_array()[1])
        # Set date
        day = int(round(t))   # ← Change float to round
        
        if day == self._current_day:
            self.outputs.update_from_array(self._cache)
            return 0.0
        # If it is the same day, the cached value is returned.
        dB = self.Epar * apar
        self._B += dB
        if dvs < 1.0:
           hi = 0.0
        else:
           hi = self.HI_max / (1.0 + np.exp(-self.kHI * (dvs - self.dHI)))
        # --- Yield
        yield_val = self._B * hi
        self._cache = np.array([dvs, yield_val], dtype=float)
        self._current_day = day
        self.outputs.update_from_array(self._cache)
        return 0.0
    @classmethod
    def info(cls):
        return {
            "type": cls.__name__,
            "description": "Harvest index and yield",
            "input_port_labels": {
               "DVS": 0,
                "APAR": 1
            },
            "output_port_labels": {
                "HI": 0,
                "Yield": 1
            },
            "parameters": {
                "HI_max": 0.5,
                "kHI": 15.0, 
                "dHI": 1.4,
                "Epar": 3.5
            }
        }
    