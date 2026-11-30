#!/usr/bin/env bash
# Inspeção inicial: tabelas de códigos e primeiras 15 linhas do CSV longo (sem ler o ficheiro todo).
D="$(dirname "$0")/../dados/brutos/Trade_DetailedTradeMatrix_E_All_Data_(Normalized)"
for f in Elements Flags; do echo "== $f"; cat "$D/Trade_DetailedTradeMatrix_E_$f.csv"; echo; done
for f in ItemCodes PartnerCountries ReporterCountries; do
  echo "== $f ($(($(wc -l < "$D/Trade_DetailedTradeMatrix_E_$f.csv")-1)) linhas)"; head -4 "$D/Trade_DetailedTradeMatrix_E_$f.csv"; done
echo "== Item 231 na tabela de códigos"; grep '^231,' "$D/Trade_DetailedTradeMatrix_E_ItemCodes.csv"
echo "== CSV longo: cabeçalho + 15 linhas"; head -16 "$D/Trade_DetailedTradeMatrix_E_All_Data_(Normalized).csv"
