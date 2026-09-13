ALTER TABLE market_events ADD CONSTRAINT uq_event_name UNIQUE (event_name);

INSERT INTO market_events (event_name, category, date_start, date_end, description) VALUES
    ('Taper Tantrum', 'Macro/EM', '2013-05-22', '2013-08-31',
     'Sharp capital outflow from EM following the Fed''s signal that it would start tapering asset purchases.'),
    ('China Stock Market Crash', 'China/EM', '2015-06-12', '2016-02-28',
     'Bursting of the Shanghai/Shenzhen equity bubble, followed by the yuan devaluation and continued turmoil into early 2016.'),
    ('US-China Trade War Escalation', 'Geopolitics', '2018-03-22', '2019-12-15',
     'Reciprocal tariffs imposed by the US and China, heavy pressure on the Asian tech sector.'),
    ('COVID-19 Global Crash', 'Global Crisis', '2020-02-19', '2020-03-23',
     'Global panic and a liquidity freeze across essentially all asset classes.'),
    ('China Tech & Education Crackdown', 'China Regulatory', '2020-11-03', '2021-12-31',
     'Suspension of the Ant Group IPO, followed by regulatory crackdowns on the tutoring sector and big tech (Alibaba, Tencent).'),
    ('Russia''s Invasion of Ukraine', 'Geopolitics/Commodities', '2022-02-24', '2022-04-30',
     'Russia removed from EM indices, sharp spike in commodity prices and inflation.'),
    ('Fed Aggressive Rate Hikes', 'Macro', '2022-03-16', '2023-07-26',
     'The fastest US rate-hiking cycle since the 1980s, driving broad dollar strength.'),
    ('Evergrande / China Property Crisis', 'China Real Estate', '2021-09-01', '2023-12-31',
     'Chinese property developer defaults and a sustained slump in domestic demand.')
ON CONFLICT (event_name) DO NOTHING;