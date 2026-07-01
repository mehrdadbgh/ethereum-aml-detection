// Detector 5: Splitting + Speed
// Wallets sending to more than 2 distinct receivers, with an
// equal-amount test on outgoing transfers (equal_split) and the time
// elapsed between first receiving funds and first forwarding them.

MATCH (splitter:Wallet)-[out:SENT]->(receiver:Wallet)
WHERE out.value_usd > 1000
  AND out.tornado_interaction = 'none'
  AND out.source_hacker IS NOT NULL
  AND (receiver.category IS NULL OR NOT (receiver.category IN ['DEX','Bridge','Mixer','Protocol','CEX']))
WITH splitter,
     out.source_hacker AS source_hacker,
     out.hop_index AS hop_index,
     count(DISTINCT receiver) AS receiver_count,
     sum(out.value_usd) AS total_sent,
     avg(out.value_usd) AS avg_tx_value,
     stDev(out.value_usd) AS tx_value_std_dev,
     min(out.timestamp) AS first_outgoing
WHERE receiver_count > 2 AND total_sent > 10000
OPTIONAL MATCH ()-[inc:SENT]->(splitter)
WHERE inc.source_hacker = source_hacker
WITH splitter, source_hacker, hop_index, receiver_count, total_sent,
     avg_tx_value, tx_value_std_dev, first_outgoing,
     min(inc.timestamp) AS first_incoming
WITH splitter, source_hacker, hop_index, receiver_count, total_sent,
     total_sent / receiver_count AS avg_per_receiver,
     CASE WHEN avg_tx_value > 0 AND tx_value_std_dev / avg_tx_value < 0.01
          THEN true ELSE false END AS equal_split,
     CASE WHEN first_incoming IS NULL THEN null
          ELSE (toInteger(first_outgoing.epochSeconds) -
                toInteger(first_incoming.epochSeconds)) / 60 END AS minutes_to_forward
WHERE minutes_to_forward IS NULL OR minutes_to_forward >= 0
RETURN splitter.address AS wallet,
       coalesce(splitter.label, '') AS wallet_label,
       source_hacker,
       hop_index,
       receiver_count,
       total_sent,
       avg_per_receiver,
       equal_split,
       minutes_to_forward
ORDER BY receiver_count DESC;
