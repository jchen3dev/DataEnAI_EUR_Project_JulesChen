CREATE OR REPLACE VIEW wijzer_staging.Dim_Datum
(
    `Datum_ID` UInt32
  , `Datum` Date
  , `Jaar` UInt16
  , `Kwartaal` UInt8
  , `JaarKwartaal` String
  , `Maandnummer` UInt8
  , `JaarMaand` String
  , `Maandnaam` String
  , `ISO_Jaar` UInt16
  , `ISO_Week` UInt8
  , `Dag` UInt8
  , `Weekdagnummer` UInt8
  , `Dagnaam` String
  , `DagVanJaar` UInt16
  , `IsWeekend` UInt8
  , `MaandBegin` Date
  , `MaandEinde` Date
  , `IsMaandBegin` UInt8
  , `IsMaandEinde` UInt8
  , `KwartaalBegin` Date
  , `JaarBegin` Date
  , `IsJaarBegin` UInt8
  , `IsJaarEinde` UInt8
  , `Schooljaar` String
  , `Schoolmaand` UInt8
)
AS WITH
    toYear(d) - toUInt16(toMonth(d) < 8) AS startjaar
SELECT
    toYYYYMMDD(d) AS Datum_ID
  , d AS Datum
  , toYear(d) AS Jaar
  , toQuarter(d) AS Kwartaal
  , concat(toString(toYear(d)), '-Q', toString(toQuarter(d))) AS JaarKwartaal
  , toMonth(d) AS Maandnummer
  , formatDateTime(d, '%Y-%m') AS JaarMaand
  , ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'][toMonth(d)] AS Maandnaam
  , toISOYear(d) AS ISO_Jaar
  , toISOWeek(d) AS ISO_Week
  , toDayOfMonth(d) AS Dag
  , toDayOfWeek(d) AS Weekdagnummer
  , ['maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag', 'zondag'][toDayOfWeek(d)] AS Dagnaam
  , toDayOfYear(d) AS DagVanJaar
  , toDayOfWeek(d) >= 6 AS IsWeekend
  , toStartOfMonth(d) AS MaandBegin
  , toLastDayOfMonth(d) AS MaandEinde
  , d = toStartOfMonth(d) AS IsMaandBegin
  , d = toLastDayOfMonth(d) AS IsMaandEinde
  , toStartOfQuarter(d) AS KwartaalBegin
  , toStartOfYear(d) AS JaarBegin
  , d = toStartOfYear(d) AS IsJaarBegin
  , toDayOfYear(addDays(d, 1)) = 1 AS IsJaarEinde
  , concat(toString(startjaar), '-', toString(startjaar + 1)) AS Schooljaar
  , toUInt8(((toMonth(d) + 4) % 12) + 1) AS Schoolmaand
FROM
(
    SELECT addDays(toDate('1990-01-01'), number) AS d
    FROM numbers(dateDiff('day', toDate('1990-01-01'), toDate('2051-01-01')))
);
