

delete from podforger_config where 1=1;
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
  VALUES ('global', 'rtf_schedule_value', '1.0', 'float',
          'Pre-launch offset = target_duration * rtf_value', true, CURRENT_DATE, CURRENT_DATE);

INSERT INTO podforger_config ("module",config_key,config_value,value_type,description,is_editable,created_date,updated_date) VALUES
	 ('tts','default_provider','chatterbox','string','Default TTS provider for new podcasts. Valid values: vibevoice, chatterbox, elevenlabs, openai, azure, custom',true,CURRENT_DATE, CURRENT_DATE),
	 ('classification','default_classification_limit','50','integer','Maximum number of articles to classify in a single batch during episode generation',true,CURRENT_DATE, CURRENT_DATE),
	 ('classification','min_relevant_articles_for_news','3','integer','Minimum number of relevant classified articles required to include news segment in episode',true,CURRENT_DATE, CURRENT_DATE),
	 ('classification','classification_timeout_seconds','120','integer','Maximum time allowed for classification batch to complete before timing out',true,CURRENT_DATE, CURRENT_DATE),
	 ('classification','auto_classify_before_generation','true','boolean','Whether to automatically classify unclassified articles before episode generation',true,CURRENT_DATE, CURRENT_DATE),
	 ('classification','max_article_age_days','7','integer','Maximum age in days for articles to be considered for classification',true,CURRENT_DATE, CURRENT_DATE),
	 ('research','research_enabled','true','boolean','Enable/disable topic research via web search',true,CURRENT_DATE, CURRENT_DATE),
	 ('research','tavily_results_count','5','integer','Number of search results to fetch per topic (1-10)',true,CURRENT_DATE, CURRENT_DATE),
	 ('research','tavily_search_depth','advanced','string','Tavily search depth: basic or advanced',true,CURRENT_DATE, CURRENT_DATE);

-- Segment delay configs: silence (in ms) prepended to each segment type during audio concatenation
INSERT INTO podforger_config ("module",config_key,config_value,value_type,description,is_editable,created_date,updated_date) VALUES
	 ('tts','intro_delay','500','integer','Delay in ms prepended to intro segment audio',true,CURRENT_DATE, CURRENT_DATE),
	 ('tts','news_delay','500','integer','Delay in ms prepended to news segment audio',true,CURRENT_DATE, CURRENT_DATE),
	 ('tts','main_trans_delay','500','integer','Delay in ms prepended to main transition segment audio',true,CURRENT_DATE, CURRENT_DATE),
	 ('tts','topics_delay','500','integer','Delay in ms prepended to topic segment audio',true,CURRENT_DATE, CURRENT_DATE),
	 ('tts','quick_trans_delay','500','integer','Delay in ms prepended to quick transition segment audio',true,CURRENT_DATE, CURRENT_DATE),
	 ('tts','outro_delay','500','integer','Delay in ms prepended to outro segment audio',true,CURRENT_DATE, CURRENT_DATE);

-- Worker configuration: controls queue worker and TTS job processing behavior
INSERT INTO podforger_config ("module",config_key,config_value,value_type,description,is_editable,created_date,updated_date) VALUES
	 ('worker','max_concurrent_tasks','5','integer','Maximum number of tasks the queue worker can process concurrently. Increase for higher throughput, decrease to reduce resource contention.',true,CURRENT_DATE, CURRENT_DATE),
	 ('worker','tts_job_processing_timeout','900','integer','Maximum time in seconds allowed for TTS job processing (not including queue wait time). Timer starts when job status changes to processing.',true,CURRENT_DATE, CURRENT_DATE),
	 ('worker','tts_job_queue_timeout','3600','integer','Maximum time in seconds a TTS job can wait in queue before timing out. Set to 0 for unlimited queue wait time.',true,CURRENT_DATE, CURRENT_DATE);
     
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
        VALUES
            ('news', 'news_article_duration', '90', 'integer',
             'Duration in seconds for each individual news article presentation', true),
            ('news', 'news_intro_duration', '30', 'integer',
             'Duration in seconds for news segment intro', true),
            ('news', 'news_outro_duration', '20', 'integer',
             'Duration in seconds for news segment outro', true),
            ('news', 'news_intro_preview_count', '5', 'integer',
             'Number of top articles to preview in news intro', true),
            ('news', 'news_transition_styles',
             '["contrast", "connection", "breaking", "deep_dive", "lighter_note", "geographic", "timeline", "expert_angle"]',
             'json',
             'Available transition styles for variety between news articles', false)	 

			 