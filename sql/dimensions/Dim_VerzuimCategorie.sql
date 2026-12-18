CREATE OR REPLACE VIEW wijzer_staging.Dim_VerzuimCategorie AS
SELECT *
FROM values(
    'VerzuimCategorieID UInt8, VerzuimCategorie String, MinDagen UInt32, MaxDagen Nullable(UInt32)'
  , (1, 'Kort verzuim', 1, 7)
  , (2, 'Middellang verzuim', 8, 42)
  , (3, 'Lang verzuim', 43, 365)
  , (4, 'Extra lang verzuim', 366, NULL)
);
