SELECT country, weight_pct::float AS weight_pct
FROM index_composition
WHERE instrument_id = (SELECT instrument_id FROM instruments WHERE ticker = 'EIMI.L')
  AND source = 'iShares (manual download)'
  AND sector = 'ALL'
  AND snapshot_date = (
      SELECT MAX(snapshot_date) FROM index_composition
      WHERE instrument_id = (SELECT instrument_id FROM instruments WHERE ticker = 'EIMI.L')
        AND source = 'iShares (manual download)'
  )
ORDER BY weight_pct DESC;
