# Search

## Indexer lag
search-indexer copies product changes into the search index every five minutes. If search shows old prices or missing products, look at the indexer queue on the "Search freshness" dashboard. A queue above 5,000 changes means the indexer is behind; the Discovery team on-call, in #search-oncall, can add workers.

## Full reindex
A full reindex rebuilds the search index from the product database and takes about 40 minutes. Run it only between 01:00 and 05:00, because it slows search for customers while it runs. Never start a second reindex while one is running.

## Relevance complaints
When customers say search returns the wrong products, collect three example searches with what they expected. Send them to the Discovery team in #search-relevance. Ranking changes go through a test with real traffic, so nothing changes the same day.
