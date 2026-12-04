# ADTNM One-Page Developer Cheat Sheet

> **Framework:** Three-Layer RFC 9675/7575-inspired DTN Management | **Baselines:** `suite24h` (`1,862` runs, `n = 19`, `202` Holm tests) | **Tests:** `24` Java tests

## Essential Build, Test & `suite24h` Verification Commands (PowerShell)
```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python install.py --one-dir ..\the-one                              # Deploy, patch ActiveRouter/EnergyModel, compile & smoke
python install.py --one-dir ..\the-one --status                     # Audit SHA-256 sync across all 79 tracked files
java -cp "..\the-one\target;..\the-one\lib\*" DtnmaUnitTests        # Verify 24 passed, 0 failed (30 assertions)
python tools\audit_suite24h_smoke.py                                # Check 6-way fate & Option E1 energy conservation
python tools\build_suite24h_package.py; python tools\plot_suite24h_figures.py  # Rebuild 202 stats & 6 figures
```

## Three-Layer Stack & Profiles (`P0–P7` Intents -> Substrate-Specific Actuation)
- **Layer 1 (`DtnmaManagedRouter`):** `Managed{SprayAndWait(233), ProphetV2(244), MaxProp(305), Epidemic(201)}` (`trackDeliveryPreds=false`; SnW `L_crit=6` parity); `Managed*Static` (`M0_STATIC`, `Tier 1`).
- **Layer 2 (`DtnmaAgent` + `DtnmaSafetyShield`):** `5`-tier critical eviction lock, byte overshoot guard, `4 B` delayed `ACK` LRU (`512` IDs, `32/contact`), `16 B` beacons, `S1` (`CritQ>=0.35/0.50` / surge), `S2` (`SoC<0.20`), `S3` (`Q>=0.78 & Dens>=5`), `S4` (`mask[0]=1` liveness). Option E1 debits `3.6 uJ/B` control TX physically (`<= 1e-4 J` conservation).
- **Layer 3 (`M2-Mob`):** `P0 SAFE_EMERGENCY_HOLD (L=1, ing=2)` | `P1 SAFE_THROTTLE_STRICT (L=2, ing=1)` | `P2 BALANCED_CONSERVATIVE (L=4)` | `P3 BALANCED_AGILE_FOCUS (L=6, bp)` | `P4 STANDARD_SPRAY (bp=off)` | `P5 EXPLORE_AGILE (L=8)`.

## Unified 24-Hour Headline Outcomes (`N=126`, `B=10M/30M`, `TTL=300m`, `n=19`)
| Finding | Comparison / Metric | Verified Result (`0.0` unique crit evicted across all `684` managed `3x3` runs) |
|---|---|---|
| **`F1b` (SnW Center)** | `Stock` -> `Static` -> **`M2-Mob`** | Alive `/120`: `51.95 -> 51.95 (ns) -> 106.37 (***)`; Crit: `76.35% -> 91.45% -> 96.92%`; Bulk: `72.92% -> 75.18% -> 76.34%` |
| **`F1` (Other Substr.)** | `M2-Mob` vs `Stock` | PRoPHETv2 Crit `+62.49 pp` (`21.86->84.35%`); Epidemic Crit `+51.00 pp`; MaxProp Crit `+24.27 pp` (`0.2/120` alive) |
| **`F3b` (4-Arm LOO)** | Disabled Rule vs `Full M2-Mob` | **PeerBP:** `-13.79` alive / `-4.50 pp` bulk; **EnergyFloor:** `-4.11` alive / `+5.49 pp` bulk; **ShortContact:** `-3.47` alive; **Dense:** `-2.26` alive |
| **`F5` (`KFCong` SOTA)** | `M2-Mob` vs `KFCong{SnW,PRoPHET}` | SnW: **`+48.37` alive**, **`+19.39 pp` Crit** (`-2.01 pp` Bulk); PRoPHETv2: **`+24.32` alive**, **`+50.72 pp` Crit**, **`+5.64 pp` Bulk** |
| **`F4` (Scale `60->500`)** | 5-Axis Cost (`N=500` SnW) | Alive `+149.53` (`461.3/476`); CPU `21.5 us`; State RAM `37.0 KB/node` (`R^2=0.99999`); Ctrl TX `0.070%` Field E |
