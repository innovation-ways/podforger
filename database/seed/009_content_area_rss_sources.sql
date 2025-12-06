
delete from content_area_rss_sources;


insert into content_area_rss_sources  (content_area_id, rss_source_id, created_at)
select 
aa.content_area_id , bb.rss_id , CURRENT_DATE
from
content_areas aa,rss_sources bb  where aa.name = 'Tech & AI' and bb.rss_name in ('Ars Technica',
'The Verge',
'TechCrunch');

