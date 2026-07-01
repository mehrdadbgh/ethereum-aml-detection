// Detector 6: Risk Scoring
// Composite 0-110 point score per wallet, combining Tornado Cash
// deposit count/value, splitting behavior, convergence behavior,
// and total value received.

MATCH (w:Wallet)
WHERE w.source_hacker IS NOT NULL
OPTIONAL MATCH (w)-[td:SENT]->()
WHERE td.tornado_interaction = 'deposit'
WITH w,
     count(td) AS tornado_deposits,
     coalesce(sum(td.value_usd), 0) AS tornado_usd
OPTIONAL MATCH (w)-[out:SENT]->(receiver:Wallet)
WHERE out.value_usd > 1000
AND out.tornado_interaction = 'none'
WITH w, tornado_deposits, tornado_usd,
     count(DISTINCT receiver) AS receivers_count
OPTIONAL MATCH (sender:Wallet)-[inc:SENT]->(w)
WHERE inc.value_usd > 1000
WITH w, tornado_deposits, tornado_usd, receivers_count,
     count(DISTINCT sender) AS senders_count,
     coalesce(sum(inc.value_usd), 0) AS total_received
WITH w,
     tornado_deposits,
     tornado_usd,
     receivers_count,
     senders_count,
     total_received,
     CASE WHEN tornado_deposits > 100 THEN 40
          WHEN tornado_deposits > 10  THEN 30
          WHEN tornado_deposits > 0   THEN 20
          ELSE 0 END AS tornado_count_score,
     CASE WHEN tornado_usd > 50000000 THEN 15
          WHEN tornado_usd > 10000000 THEN 10
          WHEN tornado_usd > 1000000  THEN 5
          ELSE 0 END AS tornado_value_score,
     CASE WHEN receivers_count > 10 THEN 25
          WHEN receivers_count > 5  THEN 20
          WHEN receivers_count > 2  THEN 10
          ELSE 0 END AS splitting_score,
     CASE WHEN senders_count > 100 THEN 20
          WHEN senders_count > 10  THEN 15
          WHEN senders_count > 5   THEN 10
          ELSE 0 END AS convergence_score,
     CASE WHEN total_received > 100000000 THEN 10
          WHEN total_received > 50000000  THEN 7
          WHEN total_received > 10000000  THEN 5
          ELSE 0 END AS value_received_score
RETURN w.address AS wallet,
       coalesce(w.label, '') AS wallet_label,
       coalesce(w.category, '') AS category,
       w.source_hacker AS source_hacker,
       w.hop_index AS hop_index,
       tornado_deposits,
       tornado_usd,
       receivers_count,
       senders_count,
       total_received,
       tornado_count_score + tornado_value_score +
       splitting_score + convergence_score +
       value_received_score AS risk_score
ORDER BY risk_score DESC
LIMIT 20;
