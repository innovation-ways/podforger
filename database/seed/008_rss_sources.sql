

delete from rss_sources where rss_name in ('Ars Technica', 'The Verge', 'TechCrunch');
INSERT INTO rss_sources (rss_name,rss_areas,feed_url,fetch_interval_minutes,is_active,created_date,last_fetched_date,description,category,updated_at) VALUES
	 ('Ars Technica','{"tech analysis",science,security,policy}','https://feeds.arstechnica.com/arstechnica/index',360,true,'2025-12-01 16:55:52.136043+00',CURRENT_DATE,NULL,NULL,CURRENT_DATE),
	 ('The Verge','{"consumer tech",culture,gadgets,software}','https://www.theverge.com/rss/index.xml',360,true,'2025-12-01 16:55:52.136043+00',CURRENT_DATE,NULL,NULL,CURRENT_DATE),
	 ('TechCrunch','{startup,"tech news","venture capital",AI}','https://techcrunch.com/feed/',360,true,'2025-12-01 16:55:52.136043+00',CURRENT_DATE,NULL,NULL,CURRENT_DATE);

     
