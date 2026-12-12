# Drainwise AI • Chennai pilot
Predict. Explain. Optimize.

Start in Velachery, Pallikaranai and Madipakkam. Expand to Perungudi and Mudichur after checking coverage. Each step gets its own tests and commit.

1. GIS. Extract roads and mapped drains, split at junctions, preserve provenance and load PostGIS. Review boundaries, drainage direction and gaps with field records. Join DEM, land cover, hourly rainfall and dated flood reports. Require reviewed matches and report missing values by area.
2. Prediction. Define the forecast horizon and verified dry controls. Compare a baseline, Random Forest and XGBoost on separate storms and held-out streets. Check recall, precision, PR-AUC and calibration before setting four risk bands. Never treat an unreported street as dry.
3. Explanation. Validate flow direction, outlets and capacities before NetworkX flow analysis. Check junction balance. Show SHAP contributions separately from physical bottlenecks.
4. Optimization. Use reviewed costs and calibrated effects in OR-Tools. Minimize cost under budget and risk targets. Test infeasible cases and downstream effects.
5. Dashboard. Serve GeoJSON, timestamps and uncertainty with FastAPI. Build React, Tailwind, Leaflet and OSM attribution. Add manual scenarios, scheduled ingestion, WebSockets, stale-feed warnings and reports.
6. Validation. Replay unseen events, compare with field observations, review recommendations with engineers, test mobile and desktop, publish limitations. No operational warnings from prototype data.
