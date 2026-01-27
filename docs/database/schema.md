# PodForger Database Schema

> **This document contains auto-generated ERD diagrams from SQLAlchemy models.**
>
> The Entity Relationship Diagram below is automatically updated when models change.
> **DO NOT EDIT** content between the SCHEMA tags - it will be overwritten.
>
> Manual descriptions, business rules, and data policies below the diagram are preserved.

---

## Entity Relationship Diagram

<!-- SCHEMA_DIAGRAM_START -->
```mermaid
erDiagram
  audio_files {
    INTEGER audio_id PK
    INTEGER episode_id FK "nullable"
    INTEGER segment_id FK "nullable"
    INTEGER bitrate "nullable"
    INTEGER channels "nullable"
    TIMESTAMP created_date
    INTEGER duration_seconds
    VARCHAR(500) file_path
    BIGINT file_size_bytes
    VARCHAR(20) file_type
    VARCHAR(20) format
    JSON processing_metadata "nullable"
    INTEGER sample_rate "nullable"
  }

  audio_generation_jobs {
    INTEGER job_id PK
    INTEGER segment_id FK
    TIMESTAMP completed_at "nullable"
    TIMESTAMP created_date
    TEXT error_message "nullable"
    INTEGER retry_count
    TIMESTAMP started_at "nullable"
    VARCHAR(20) status
    VARCHAR(50) tts_provider
    VARCHAR(200) voice_id
  }

  audit_logs {
    INTEGER log_id PK
    INTEGER user_id FK "nullable"
    JSON action_details "nullable"
    VARCHAR(100) action_type
    TIMESTAMP created_date
    TEXT error_message "nullable"
    VARCHAR(45) ip_address "nullable"
    INTEGER resource_id "nullable"
    VARCHAR(100) resource_type "nullable"
    INTEGER success
    TEXT user_agent "nullable"
  }

  casters {
    INTEGER caster_id PK
    INTEGER caster_ref_id FK "nullable"
    INTEGER podcast_id FK "nullable"
    TEXT caster_bio
    VARCHAR(200) caster_name
    TIMESTAMP created_date
    ARRAY expertise_areas "nullable"
    BOOLEAN is_active
    VARCHAR(10) language_code
    JSONB personality_traits "nullable"
    VARCHAR(255) profile_pic "nullable"
    VARCHAR(50) role
    VARCHAR(200) voice_filename "nullable"
    INTEGER voice_pitch
    VARCHAR(50) voice_provider "nullable"
    INTEGER voice_speed
  }

  casters_ref {
    INTEGER caster_ref_id PK
    VARCHAR(50) content_area_slug FK
    TEXT caster_bio
    VARCHAR(100) caster_name
    TIMESTAMP created_date
    ARRAY expertise_areas "nullable"
    BOOLEAN is_active
    VARCHAR(10) language_code
    JSONB personality_traits "nullable"
    VARCHAR(255) profile_pic "nullable"
    TIMESTAMP updated_date
    VARCHAR(255) voice_filename
  }

  classification_jobs {
    INTEGER job_id PK
    INTEGER llm_config_id FK "nullable"
    INTEGER podcast_id FK
    INTEGER articles_classified_relevant
    INTEGER articles_failed
    INTEGER articles_processed
    TIMESTAMP completed_at "nullable"
    TEXT error_message "nullable"
    VARCHAR(50) job_type
    TIMESTAMP started_at "nullable"
    VARCHAR(20) status
    INTEGER total_articles
  }

  consumption_records {
    INTEGER consumption_record_id PK
    INTEGER source_usage_record_id FK "nullable,indexed"
    INTEGER usage_record_id FK "indexed"
    DATETIME created_at
    INTEGER minutes
    VARCHAR(20) source_type "indexed"
  }

  content_area_rss_sources {
    INTEGER content_area_rss_source_id PK
    INTEGER content_area_id FK
    INTEGER rss_source_id FK
    TIMESTAMP created_at "nullable"
  }

  content_areas {
    INTEGER content_area_id PK
    TIMESTAMP created_at "nullable"
    VARCHAR(100) default_cover_filename "nullable"
    TEXT description "nullable"
    INTEGER display_order "nullable"
    VARCHAR(50) icon_name "nullable"
    BOOLEAN is_active "nullable"
    VARCHAR(100) name UK
    VARCHAR(100) slug UK
    TIMESTAMP updated_at "nullable"
  }

  email_change_requests {
    INTEGER request_id PK
    INTEGER user_id FK "indexed"
    VARCHAR(255) cancellation_token "indexed"
    TIMESTAMP cancelled_at "nullable"
    TIMESTAMP completed_at "nullable"
    TIMESTAMP expires_at
    VARCHAR(255) new_email
    VARCHAR(255) old_email
    TIMESTAMP requested_at
    VARCHAR(45) source_ip "nullable"
    VARCHAR(20) status
    VARCHAR(255) verification_token "indexed"
    TIMESTAMP verified_at "nullable"
  }

  email_verification_events {
    INTEGER event_id PK
    INTEGER user_id FK "nullable,indexed"
    JSONB brevo_event_data "nullable"
    VARCHAR(255) brevo_message_id "nullable"
    TIMESTAMP created_at "indexed"
    VARCHAR(255) email_address "indexed"
    TEXT error_message "nullable"
    VARCHAR(20) event_status
    VARCHAR(50) event_type "indexed"
    VARCHAR(45) source_ip "nullable"
    TEXT user_agent "nullable"
  }

  episode_articles {
    INTEGER episode_article_id PK
    INTEGER article_id FK
    INTEGER episode_id FK
    TIMESTAMP assigned_date
    INTEGER presentation_order "nullable"
    VARCHAR(50) used_in_segment "nullable"
  }

  episode_publishing_jobs {
    INTEGER job_id PK
    INTEGER episode_id FK
    TIMESTAMP completed_at "nullable"
    TIMESTAMP created_date
    TEXT error_message "nullable"
    VARCHAR(100) publish_target
    TEXT published_url "nullable"
    JSON publishing_metadata "nullable"
    INTEGER retry_count
    TIMESTAMP started_at "nullable"
    VARCHAR(20) status
  }

  episode_segment_casters {
    INTEGER segment_caster_id PK
    INTEGER caster_id FK
    INTEGER segment_id FK
    INTEGER caster_order
  }

  episode_segments {
    INTEGER segment_id PK
    INTEGER episode_id FK
    INTEGER llm_config_id FK "nullable"
    INTEGER topic_id FK "nullable"
    INTEGER audio_duration_seconds "nullable"
    VARCHAR(500) audio_file_path "nullable"
    TIMESTAMP created_date
    TEXT error_message "nullable"
    VARCHAR(100) job_id "nullable"
    INTEGER llm_attempts
    NUMERIC(10-4) llm_cost "nullable"
    ARRAY participating_casters "nullable"
    TEXT script_text
    INTEGER segment_order
    VARCHAR(50) segment_type
    VARCHAR(20) status
  }

  episode_status_mappings {
    INTEGER mapping_id PK
    VARCHAR(50) color "nullable"
    TIMESTAMP created_date
    VARCHAR(50) db_status UK "indexed"
    TEXT description "nullable"
    VARCHAR(50) display_status
    VARCHAR(50) icon "nullable"
    TIMESTAMP updated_date
  }

  episode_sub_segments {
    INTEGER sub_segment_id PK
    INTEGER article_id FK "nullable,indexed"
    INTEGER segment_id FK "indexed"
    FLOAT audio_duration_seconds "nullable"
    VARCHAR(500) audio_file_path "nullable"
    TIMESTAMP created_at
    TEXT error_message "nullable"
    TEXT script_text
    VARCHAR(20) status
    INTEGER sub_segment_order
    VARCHAR(50) sub_segment_type
    TIMESTAMP updated_at
  }

  episode_topics {
    INTEGER episode_topic_id PK
    INTEGER episode_id FK
    INTEGER topic_id FK
    TIMESTAMP assigned_date
    INTEGER time_allocated_minutes "nullable"
    INTEGER topic_order
  }

  episodes {
    INTEGER episode_id PK
    INTEGER podcast_id FK
    TIMESTAMP archived_at "nullable"
    INTEGER audio_duration_seconds "nullable"
    VARCHAR(500) audio_file_path "nullable"
    BIGINT audio_file_size_bytes "nullable"
    TIMESTAMP completed_date "nullable"
    TIMESTAMP created_date
    TEXT description "nullable"
    INTEGER episode_number
    BOOLEAN is_active
    BOOLEAN is_public
    INTEGER play_count
    TIMESTAMP public_published_date "nullable"
    TIMESTAMP published_date "nullable"
    TEXT script_content "nullable"
    VARCHAR(20) status
    VARCHAR(200) title "nullable"
    DECIMAL(10-4) total_cost_usd
    TIMESTAMP updated_at
  }

  feedback_submissions {
    INTEGER feedback_id PK
    INTEGER user_id FK "nullable,indexed"
    TEXT admin_notes "nullable"
    DATETIME created_date "indexed"
    VARCHAR(255) email "indexed"
    VARCHAR(50) feedback_type
    VARCHAR(45) ip_address
    TEXT message
    VARCHAR(100) product_interest "nullable"
    VARCHAR(500) source_page "nullable"
    VARCHAR(20) status "indexed"
    VARCHAR(500) subject "nullable"
    DATETIME updated_date
    VARCHAR(500) user_agent "nullable"
  }

  invoices {
    INTEGER invoice_id PK
    INTEGER subscription_id FK "nullable,indexed"
    INTEGER user_id FK "indexed"
    INTEGER amount_subtotal_cents
    INTEGER amount_tax_cents
    INTEGER amount_total_cents
    DATETIME created_at
    VARCHAR(3) currency
    VARCHAR(50) invoice_type
    DATETIME paid_at "nullable"
    DATETIME period_end "nullable"
    DATETIME period_start "nullable"
    VARCHAR(50) status
    VARCHAR(255) stripe_invoice_id UK "indexed"
  }

  llm_configurations {
    INTEGER llm_config_id PK
    JSON additional_parameters "nullable"
    VARCHAR(500) api_endpoint "nullable"
    VARCHAR(200) api_key_env_var "nullable"
    VARCHAR(200) config_name UK
    FLOAT cost_per_1k_input_tokens
    FLOAT cost_per_1k_output_tokens
    TIMESTAMP created_date
    BOOLEAN is_active
    BOOLEAN is_default_for_context
    INTEGER max_tokens "nullable"
    VARCHAR(200) model_name
    INTEGER priority
    VARCHAR(50) provider_name
    FLOAT temperature "nullable"
    FLOAT top_p "nullable"
    TIMESTAMP updated_date "nullable"
    VARCHAR(50) usage_context "nullable"
  }

  llm_usage_logs {
    INTEGER log_id PK
    INTEGER llm_config_id FK "nullable"
    INTEGER user_id FK "nullable"
    NUMERIC(10-4) cost_usd
    TIMESTAMP created_date
    INTEGER input_tokens
    INTEGER latency_ms "nullable"
    VARCHAR(200) model_used
    VARCHAR(100) operation_type
    INTEGER output_tokens
    VARCHAR(50) provider
    VARCHAR(100) request_id "nullable"
    INTEGER total_tokens
  }

  metrics {
    INTEGER metric_id PK
    JSON labels "nullable"
    VARCHAR(200) metric_name
    VARCHAR(20) metric_type
    FLOAT metric_value
    TIMESTAMP recorded_date
    VARCHAR(100) source "nullable"
    VARCHAR(50) unit "nullable"
  }

  minute_packages {
    INTEGER package_id PK
    DATETIME created_at
    VARCHAR(3) currency
    TEXT description "nullable"
    VARCHAR(100) display_name
    INTEGER expires_months
    BOOLEAN is_active
    BOOLEAN is_popular
    INTEGER minutes
    VARCHAR(50) name UK
    INTEGER price_cents
    INTEGER savings_percent "nullable"
    INTEGER sort_order
    VARCHAR(100) stripe_price_id "nullable"
    DATETIME updated_at
  }

  minute_purchases {
    INTEGER purchase_id PK
    INTEGER user_id FK
    TIMESTAMP created_date
    INTEGER minutes_purchased
    DECIMAL(10-2) price_usd
    VARCHAR(20) status
    VARCHAR(255) stripe_payment_intent "nullable"
  }

  password_reset_tokens {
    INTEGER token_id PK
    INTEGER user_id FK "indexed"
    TIMESTAMP created_at
    TIMESTAMP expires_at
    VARCHAR(255) token UK "indexed"
    TIMESTAMP used_at "nullable"
  }

  payment_methods {
    INTEGER payment_method_id PK
    INTEGER subscription_id FK "nullable,indexed"
    INTEGER user_id FK "indexed"
    VARCHAR(50) card_brand "nullable"
    INTEGER card_exp_month "nullable"
    INTEGER card_exp_year "nullable"
    VARCHAR(4) card_last4 "nullable"
    DATETIME created_at
    BOOLEAN is_default
    VARCHAR(50) payment_type
    VARCHAR(255) stripe_payment_method_id UK "indexed"
    DATETIME updated_at
  }

  podcast_config {
    INTEGER config_id PK
    INTEGER podcast_id FK
    VARCHAR(100) config_name
    TEXT config_value
    TIMESTAMP created_date
    TIMESTAMP updated_date
  }

  podcast_content_areas {
    INTEGER podcast_content_area_id PK
    INTEGER content_area_id FK
    INTEGER podcast_id FK
    TIMESTAMP created_at "nullable"
  }

  podcast_rss_articles {
    INTEGER podcast_article_id PK
    INTEGER article_id FK
    INTEGER classification_id FK "nullable"
    INTEGER episode_id FK "nullable"
    INTEGER podcast_id FK
    TIMESTAMP created_date
    FLOAT relevance_score "nullable"
    TIMESTAMP selected_date "nullable"
    BOOLEAN should_include
    TIMESTAMP used_date "nullable"
  }

  podcast_rss_sources {
    INTEGER podcast_rss_id PK
    INTEGER podcast_id FK
    INTEGER rss_id FK
  }

  podcast_topics {
    INTEGER podcast_topic_id PK
    INTEGER podcast_id FK
    TIMESTAMP created_date
    TEXT topic_keywords
    VARCHAR(200) topic_name
    INTEGER topic_priority
  }

  podcasts {
    INTEGER podcast_id PK
    INTEGER user_id FK
    TIMESTAMP archived_at "nullable"
    BLOB cover_image "nullable"
    VARCHAR(50) cover_image_content_type "nullable"
    TIMESTAMP created_date
    TEXT description "nullable"
    TEXT description_llm "nullable"
    ARRAY eligible_guest_casters "nullable"
    ARRAY eligible_host_casters "nullable"
    VARCHAR(20) episode_frequency
    BOOLEAN is_active
    BOOLEAN is_public
    BOOLEAN landing_page_eligible
    VARCHAR(10) language_code
    JSONB publication_schedule "nullable"
    BOOLEAN read_only
    JSONB segment_mix "nullable"
    VARCHAR(20) status
    INTEGER subscriber_count
    INTEGER target_duration_minutes
    VARCHAR(200) title
    TEXT topic_focus "nullable"
    INTEGER total_play_count
    VARCHAR(50) tts_provider
    TIMESTAMP updated_at
  }

  podforger_config {
    INTEGER config_id PK
    VARCHAR(100) config_key
    TEXT config_value
    TIMESTAMP created_date
    TEXT description "nullable"
    BOOLEAN is_editable
    VARCHAR(50) module
    TIMESTAMP updated_date
    VARCHAR(20) value_type
  }

  prompt_templates {
    INTEGER template_id PK
    INTEGER suggested_llm_config_id FK "nullable"
    TIMESTAMP created_date
    TEXT description "nullable"
    INTEGER is_active
    TEXT system_prompt "nullable"
    VARCHAR(200) template_name UK
    VARCHAR(100) template_type
    TIMESTAMP updated_date
    TEXT user_prompt_template
    JSON variables "nullable"
    INTEGER version
  }

  rss_article_classifications {
    INTEGER classification_id PK
    INTEGER article_id FK
    INTEGER llm_config_id FK "nullable"
    INTEGER podcast_id FK
    TEXT article_summary "nullable"
    TIMESTAMP classified_date
    INTEGER confidence_score "nullable"
    FLOAT cost_eur "nullable"
    ARRAY extracted_topics "nullable"
    BOOLEAN is_relevant "nullable"
    VARCHAR(255) langfuse_trace_id "nullable"
    VARCHAR(100) llm_model "nullable"
    VARCHAR(50) llm_provider "nullable"
    TEXT reasoning_snippet "nullable"
    VARCHAR(20) status
    INTEGER tokens_input "nullable"
    INTEGER tokens_output "nullable"
    INTEGER tokens_used "nullable"
  }

  rss_articles {
    INTEGER article_id PK
    INTEGER source_id FK
    VARCHAR(200) author "nullable"
    TEXT content "nullable"
    TEXT description "nullable"
    TIMESTAMP fetched_date
    TIMESTAMP published_date
    TEXT summary "nullable"
    TEXT title
    TEXT url
  }

  rss_fetch_jobs {
    INTEGER job_id PK
    INTEGER source_id FK "nullable"
    INTEGER articles_duplicate
    INTEGER articles_error
    INTEGER articles_fetched
    INTEGER articles_new
    TIMESTAMP completed_at "nullable"
    TEXT error_message "nullable"
    TIMESTAMP started_at
    VARCHAR(20) status
  }

  rss_sources {
    INTEGER rss_id PK
    VARCHAR(100) category "nullable"
    TIMESTAMP created_date
    TEXT description "nullable"
    TEXT feed_url
    INTEGER fetch_interval_minutes
    BOOLEAN is_active
    TIMESTAMP last_fetched_date "nullable"
    ARRAY rss_areas "nullable"
    VARCHAR(200) rss_name
    TIMESTAMP updated_at
  }

  schedule_run_history {
    INTEGER run_id PK
    INTEGER episode_id FK "nullable"
    INTEGER podcast_id FK "nullable,indexed"
    INTEGER schedule_id FK "indexed"
    DATETIME completed_at "nullable"
    DATETIME created_date "indexed"
    INTEGER duration_ms "nullable"
    TEXT error_message "nullable"
    JSONB quota_info "nullable"
    VARCHAR(20) run_status "indexed"
    DATETIME started_at
  }

  scheduled_episodes {
    INTEGER schedule_id PK
    INTEGER podcast_id FK
    TIMESTAMP created_date
    INTEGER is_active
    TIMESTAMP next_run_date "nullable"
    VARCHAR(50) schedule_days "nullable"
    INTEGER schedule_interval_hours "nullable"
    VARCHAR(8) schedule_time "nullable"
    VARCHAR(20) schedule_type
  }

  scheduled_tasks {
    INTEGER schedule_id PK
    INTEGER consecutive_failures
    DATETIME created_date
    VARCHAR(100) cron_expression
    TEXT description "nullable"
    BOOLEAN is_active "indexed"
    TEXT last_error_message "nullable"
    DATETIME last_run "nullable"
    INTEGER last_task_id "nullable"
    DATETIME next_run "nullable,indexed"
    VARCHAR(50) pause_reason "nullable"
    JSONB payload_template
    INTEGER run_count
    VARCHAR(100) task_type "indexed"
    DATETIME updated_date
    VARCHAR(50) user_timezone "nullable"
  }

  security_incidents {
    INTEGER incident_id PK
    INTEGER resolved_by FK "nullable"
    INTEGER user_id FK "nullable"
    TEXT description
    TIMESTAMP detected_date
    VARCHAR(100) incident_type
    TEXT resolution_notes "nullable"
    TIMESTAMP resolved_date "nullable"
    VARCHAR(20) severity
    VARCHAR(45) source_ip "nullable"
    VARCHAR(20) status
  }

  stripe_webhook_events {
    INTEGER webhook_event_id PK
    VARCHAR(50) api_version "nullable"
    VARCHAR(100) event_type "indexed"
    JSONB payload
    BOOLEAN processed "indexed"
    DATETIME processed_at "nullable"
    TEXT processing_error "nullable"
    DATETIME received_at "indexed"
    VARCHAR(255) stripe_event_id UK "indexed"
  }

  subscription_plans {
    INTEGER plan_id PK
    VARCHAR(20) billing_interval
    DATETIME created_at
    VARCHAR(3) currency
    TEXT description "nullable"
    VARCHAR(100) display_name
    BOOLEAN is_active "indexed"
    INTEGER monthly_minutes
    VARCHAR(50) name UK "indexed"
    INTEGER plan_group_id "nullable"
    INTEGER price_cents
    VARCHAR(255) stripe_price_id "nullable"
    VARCHAR(255) stripe_product_id "nullable"
    DATETIME updated_at
  }

  subscriptions {
    INTEGER subscription_id PK
    INTEGER plan_id FK "indexed"
    INTEGER user_id FK "indexed"
    BOOLEAN cancel_at_period_end
    DATETIME canceled_at "nullable"
    DATETIME created_at
    DATETIME current_period_end
    DATETIME current_period_start
    INTEGER locked_price_cents "nullable"
    VARCHAR(50) status
    VARCHAR(255) stripe_customer_id "indexed"
    VARCHAR(255) stripe_subscription_id UK "nullable,indexed"
    VARCHAR(20) tier "indexed"
    DATETIME updated_at
  }

  task_queue {
    INTEGER task_id PK
    DATETIME completed_at "nullable"
    DATETIME created_date
    TEXT error_message "nullable"
    INTEGER max_retries
    INTEGER priority
    INTEGER progress_percentage
    JSONB result "nullable"
    INTEGER retry_count
    DATETIME scheduled_for "nullable,indexed"
    DATETIME started_at "nullable"
    VARCHAR(20) status "indexed"
    JSONB task_payload
    VARCHAR(100) task_type "indexed"
  }

  tier_configurations {
    INTEGER id PK
    BOOLEAN can_publish_publicly
    DATETIME created_at
    TEXT description "nullable"
    VARCHAR(100) display_name
    BOOLEAN has_analytics
    BOOLEAN has_rss_feeds
    BOOLEAN has_youtube_integration
    BOOLEAN is_active "indexed"
    INTEGER max_episode_duration_minutes
    INTEGER max_podcasts "nullable"
    INTEGER monthly_minutes_quota
    INTEGER retention_days
    INTEGER sort_order
    VARCHAR(50) tier_name UK "indexed"
    DATETIME updated_at
  }

  topic_research_jobs {
    INTEGER job_id PK
    INTEGER llm_config_id FK "nullable"
    INTEGER topic_id FK
    TIMESTAMP completed_at "nullable"
    TEXT error_message "nullable"
    TEXT research_summary "nullable"
    INTEGER search_queries_generated
    INTEGER search_results_fetched
    TIMESTAMP started_at "nullable"
    VARCHAR(20) status
  }

  topic_search_results {
    INTEGER result_id PK
    INTEGER topic_id FK
    TIMESTAMP fetched_date
    INTEGER position "nullable"
    INTEGER relevance_score "nullable"
    TEXT result_content "nullable"
    TEXT result_snippet "nullable"
    TEXT result_summary "nullable"
    VARCHAR(500) result_title
    TEXT result_url
    VARCHAR(50) search_provider
    VARCHAR(500) search_query
  }

  topics {
    INTEGER topic_id PK
    INTEGER podcast_id FK "indexed"
    INTEGER used_in_episode_id FK "nullable"
    TIMESTAMP created_date
    BOOLEAN is_used
    INTEGER relevance_score "nullable"
    INTEGER source_article_count
    VARCHAR(20) status "indexed"
    TEXT topic_description "nullable"
    VARCHAR(20) topic_source "indexed"
    VARCHAR(300) topic_title
  }

  tts_jobs {
    INTEGER job_id PK
    INTEGER segment_id FK "indexed"
    INTEGER sub_segment_id FK "nullable,indexed"
    VARCHAR(100) worker_id FK "nullable"
    FLOAT audio_duration_seconds "nullable"
    TEXT audio_file_path "nullable"
    BIGINT audio_file_size_bytes "nullable"
    TIMESTAMP completed_at "nullable"
    TIMESTAMP created_at
    JSONB error_details "nullable"
    TEXT error_message "nullable"
    VARCHAR(10) language_code
    INTEGER max_retries
    INTEGER num_speakers
    INTEGER priority
    FLOAT processing_time_seconds "nullable"
    INTEGER progress_percent
    INTEGER retry_count
    TEXT script_text
    TIMESTAMP started_at "nullable"
    VARCHAR(50) status "indexed"
    TIMESTAMP submitted_at "indexed"
    VARCHAR(50) tts_provider
    TIMESTAMP updated_at
    INTEGER validation_attempts
    JSONB voice_files
  }

  tts_workers {
    VARCHAR(100) worker_id PK
    INTEGER current_job_id FK "nullable"
    INTEGER gpu_memory_total_mb "nullable"
    INTEGER gpu_memory_used_mb "nullable"
    INTEGER jobs_completed
    INTEGER jobs_failed
    TIMESTAMP last_heartbeat
    TIMESTAMP registered_at
    VARCHAR(50) status
    TIMESTAMP updated_at
  }

  usage_records {
    INTEGER usage_record_id PK
    INTEGER episode_id FK "nullable"
    INTEGER invoice_id FK "nullable"
    INTEGER user_id FK
    DATETIME created_at
    TEXT description "nullable"
    DATETIME expires_at "nullable"
    INTEGER minutes
    VARCHAR(20) record_type
  }

  user_api_keys {
    INTEGER api_key_id PK
    INTEGER user_id FK
    VARCHAR(255) api_key UK
    TIMESTAMP created_date
    TIMESTAMP expires_at "nullable"
    INTEGER is_active
    VARCHAR(200) key_name
    TIMESTAMP last_used_date "nullable"
  }

  user_episode_views {
    INTEGER view_id PK
    INTEGER episode_id FK "indexed"
    INTEGER podcast_id FK "indexed"
    INTEGER user_id FK "indexed"
    BOOLEAN completed
    TIMESTAMP first_viewed_at
    TIMESTAMP last_viewed_at
    INTEGER playback_position_seconds "nullable"
    INTEGER view_count
  }

  user_notifications {
    INTEGER notification_id PK
    INTEGER user_id FK "indexed"
    VARCHAR(500) action_url "nullable"
    DATETIME created_date "indexed"
    BOOLEAN is_read
    TEXT message
    VARCHAR(50) notification_type
    INTEGER related_entity_id "nullable"
    VARCHAR(50) related_entity_type "nullable"
    VARCHAR(200) title
  }

  user_podcast_subscriptions {
    INTEGER subscription_id PK
    INTEGER podcast_id FK "indexed"
    INTEGER user_id FK "indexed"
    BOOLEAN is_active
    TIMESTAMP last_viewed_at "nullable"
    BOOLEAN notification_enabled
    TIMESTAMP subscribed_at
  }

  user_podcasts {
    INTEGER id PK
    INTEGER podcast_id FK
    INTEGER user_id FK
    TIMESTAMP created_date
    VARCHAR(20) role
  }

  user_preferences {
    INTEGER preference_id PK
    INTEGER user_id FK
    TIMESTAMP created_date
    BOOLEAN email_marketing
    BOOLEAN email_on_episode_complete
    BOOLEAN email_on_episode_error
    BOOLEAN email_on_podcast_invite
    BOOLEAN email_on_quota_insufficient
    BOOLEAN email_on_schedule_paused
    BOOLEAN email_weekly_digest
    VARCHAR(20) theme
    VARCHAR(50) timezone
    TIMESTAMP updated_date
  }

  user_roles {
    INTEGER user_role_id PK
    INTEGER granted_by FK "nullable"
    INTEGER user_id FK
    TIMESTAMP granted_date
    VARCHAR(50) role_name
  }

  user_sessions {
    INTEGER session_id PK
    INTEGER user_id FK
    TIMESTAMP created_date
    TIMESTAMP expires_at
    VARCHAR(45) ip_address "nullable"
    TIMESTAMP last_activity "nullable"
    VARCHAR(255) session_token UK
    TEXT user_agent "nullable"
  }

  user_subscriptions {
    INTEGER subscription_id PK
    INTEGER user_id FK
    BOOLEAN cancel_at_period_end
    TIMESTAMP created_date
    INTEGER minute_quota
    INTEGER minutes_used
    TIMESTAMP period_end "nullable"
    TIMESTAMP period_start
    VARCHAR(50) plan_name
    VARCHAR(20) status
    VARCHAR(255) stripe_customer_id "nullable"
    VARCHAR(255) stripe_subscription_id UK "nullable"
    TIMESTAMP updated_date
  }

  users {
    INTEGER user_id PK
    BLOB avatar_data "nullable"
    VARCHAR(50) avatar_mime_type "nullable"
    TIMESTAMP avatar_updated_date "nullable"
    CHAR(2) country "nullable"
    TIMESTAMP created_date
    TIMESTAMP deleted_at "nullable,indexed"
    VARCHAR(255) email UK "indexed"
    VARCHAR(100) first_name "nullable"
    VARCHAR(255) google_id UK "nullable,indexed"
    VARCHAR(1024) hashed_password
    BOOLEAN is_active
    BOOLEAN is_superuser
    BOOLEAN is_verified
    TIMESTAMP last_login "nullable"
    VARCHAR(100) last_name "nullable"
    VARCHAR(10) preferred_language
    VARCHAR(255) reset_token "nullable"
    TIMESTAMP reset_token_exp "nullable"
    VARCHAR(20) role
    ENUM status "indexed"
    VARCHAR(50) timezone
    TIMESTAMP updated_date
    VARCHAR(255) verification_token "nullable"
  }

  episode_segments ||--o{ audio_files : segment_id
  episodes ||--o{ audio_files : episode_id
  episode_segments ||--o{ audio_generation_jobs : segment_id
  users ||--o{ audit_logs : user_id
  podcasts ||--o{ casters : podcast_id
  casters_ref ||--o{ casters : caster_ref_id
  content_areas ||--o{ casters_ref : content_area_slug
  podcasts ||--o{ classification_jobs : podcast_id
  llm_configurations ||--o{ classification_jobs : llm_config_id
  usage_records ||--o{ consumption_records : usage_record_id
  usage_records ||--o{ consumption_records : source_usage_record_id
  content_areas ||--o{ content_area_rss_sources : content_area_id
  rss_sources ||--o{ content_area_rss_sources : rss_source_id
  users ||--o{ email_change_requests : user_id
  users ||--o{ email_verification_events : user_id
  episodes ||--o{ episode_articles : episode_id
  rss_articles ||--o{ episode_articles : article_id
  episodes ||--o{ episode_publishing_jobs : episode_id
  episode_segments ||--o{ episode_segment_casters : segment_id
  casters ||--o{ episode_segment_casters : caster_id
  episodes ||--o{ episode_segments : episode_id
  llm_configurations ||--o{ episode_segments : llm_config_id
  topics ||--o{ episode_segments : topic_id
  episode_segments ||--o{ episode_sub_segments : segment_id
  rss_articles ||--o{ episode_sub_segments : article_id
  episodes ||--o{ episode_topics : episode_id
  topics ||--o{ episode_topics : topic_id
  podcasts ||--o{ episodes : podcast_id
  users ||--o{ feedback_submissions : user_id
  users ||--o{ invoices : user_id
  subscriptions ||--o{ invoices : subscription_id
  llm_configurations ||--o{ llm_usage_logs : llm_config_id
  users ||--o{ llm_usage_logs : user_id
  users ||--o{ minute_purchases : user_id
  users ||--o{ password_reset_tokens : user_id
  users ||--o{ payment_methods : user_id
  subscriptions ||--o{ payment_methods : subscription_id
  podcasts ||--o{ podcast_config : podcast_id
  podcasts ||--o{ podcast_content_areas : podcast_id
  content_areas ||--o{ podcast_content_areas : content_area_id
  podcasts ||--o{ podcast_rss_articles : podcast_id
  rss_articles ||--o{ podcast_rss_articles : article_id
  rss_article_classifications ||--o{ podcast_rss_articles : classification_id
  episodes ||--o{ podcast_rss_articles : episode_id
  podcasts ||--o{ podcast_rss_sources : podcast_id
  rss_sources ||--o{ podcast_rss_sources : rss_id
  podcasts ||--o{ podcast_topics : podcast_id
  users ||--o{ podcasts : user_id
  llm_configurations ||--o{ prompt_templates : suggested_llm_config_id
  rss_articles ||--o{ rss_article_classifications : article_id
  podcasts ||--o{ rss_article_classifications : podcast_id
  llm_configurations ||--o{ rss_article_classifications : llm_config_id
  rss_sources ||--o{ rss_articles : source_id
  rss_sources ||--o{ rss_fetch_jobs : source_id
  scheduled_tasks ||--o{ schedule_run_history : schedule_id
  podcasts ||--o{ schedule_run_history : podcast_id
  episodes ||--o{ schedule_run_history : episode_id
  podcasts ||--o{ scheduled_episodes : podcast_id
  users ||--o{ security_incidents : user_id
  users ||--o{ security_incidents : resolved_by
  users ||--o| subscriptions : user_id
  subscription_plans ||--o{ subscriptions : plan_id
  topics ||--o{ topic_research_jobs : topic_id
  llm_configurations ||--o{ topic_research_jobs : llm_config_id
  topics ||--o{ topic_search_results : topic_id
  podcasts ||--o{ topics : podcast_id
  episodes ||--o{ topics : used_in_episode_id
  episode_segments ||--o{ tts_jobs : segment_id
  episode_sub_segments ||--o{ tts_jobs : sub_segment_id
  tts_workers ||--o{ tts_jobs : worker_id
  tts_jobs ||--o{ tts_workers : current_job_id
  users ||--o{ usage_records : user_id
  invoices ||--o{ usage_records : invoice_id
  episodes ||--o{ usage_records : episode_id
  users ||--o{ user_api_keys : user_id
  users ||--o{ user_episode_views : user_id
  episodes ||--o{ user_episode_views : episode_id
  podcasts ||--o{ user_episode_views : podcast_id
  users ||--o{ user_notifications : user_id
  users ||--o{ user_podcast_subscriptions : user_id
  podcasts ||--o{ user_podcast_subscriptions : podcast_id
  users ||--o{ user_podcasts : user_id
  podcasts ||--o{ user_podcasts : podcast_id
  users ||--o| user_preferences : user_id
  users ||--o{ user_roles : user_id
  users ||--o{ user_roles : granted_by
  users ||--o{ user_sessions : user_id
  users ||--o| user_subscriptions : user_id
```

_Generated: 2026-01-27 09:54:50 | Tables: 65_
<!-- SCHEMA_DIAGRAM_END -->

---

## Schema Overview

**Table Count**: 60 tables (excluding alembic_version) across 8 categories:

| Category | Count | Tables |
|----------|-------|--------|
| Core Platform | 9 | podcasts, casters, casters_ref, content_areas, podcast_content_areas, content_area_rss_sources, scheduled_episodes, scheduled_tasks, schedule_run_history |
| Configuration | 1 | podforger_config |
| Authentication & User Management | 12 | users, user_preferences, user_sessions, password_reset_tokens, user_api_keys, user_roles, email_verification_events, email_change_requests, user_notifications, feedback_submissions, user_podcast_subscriptions, user_episode_views |
| Payment & Subscription | 9 | subscription_plans, tier_configurations, subscriptions, payment_methods, invoices, usage_records, consumption_records, minute_packages, stripe_webhook_events |
| Task Processing & Queue | 2 | task_queue, task_executions |
| Audit & Security | 3 | audit_logs, login_attempts, api_rate_limits |
| RSS & Content | 5 | rss_sources, rss_articles, podcast_rss_sources, rss_article_classifications, content_area_rss_sources |
| Episodes & Audio | 12 | episodes, episode_segments, episode_segment_casters, episode_segment_articles, tts_jobs, tts_workers, audio_files, episode_status_mappings, episode_sub_segments |
| LLM & Classification | 5 | llm_configurations, classification_jobs, prompt_templates, article_classifications |
| Topics & Research | 3 | topics, podcast_topics, topic_research_cache |

---

## Important Notes

### PostgreSQL Naming Conventions

- **Sequence Names**: Follow pattern `tablename_columnname_seq` (e.g., `podcasts_podcast_id_seq`)
- **Constraint Names**: Follow PostgreSQL naming convention defined in `app/core/database.py`
- **Junction Tables**: Many-to-many relationships use junction tables (e.g., `podcast_rss_sources`, `episode_segment_casters`)

### Schema Alignment

This documentation is synchronized with Alembic migrations. The ERD diagram is auto-generated from SQLAlchemy models which are the single source of truth.

---

## Business Rules & Data Policies

### Core Domain Rules

#### Podcasts
- Each user can own multiple podcasts (tier-limited)
- Public podcasts (`is_public=true`) are discoverable via search
- Podcasts can be soft-deleted via `status='deleted'`
- `read_only=true` indicates tier downgrade - podcast is frozen
- `landing_page_eligible=true` for featured podcasts on public landing page

#### Casters (Hosts & Guests)
- Casters are NOT tied to specific podcasts (global caster pool)
- Podcasts reference casters via `eligible_host_casters` and `eligible_guest_casters` arrays
- `casters_ref` table provides master templates for podcast wizard
- Profile pictures stored in `frontend/public/assets/caster_pics/`

#### Episodes
- Episodes belong to exactly one podcast
- Episode state machine defined in `episode_status_mappings`
- Audio files stored via configured storage provider (local or S3)
- Sub-segments (`episode_sub_segments`) enable parallel TTS processing

### Authentication & Security

#### Users
- Email must be unique and verified before full account activation
- Soft-deleted users retain data for 30 days
- Password reset tokens expire after 1 hour

#### Rate Limiting
- API rate limits tracked in `api_rate_limits` table
- Login attempts tracked for brute-force protection

### Billing & Subscriptions

#### Subscription Tiers
- Tier configurations in `tier_configurations` define limits
- Usage tracked in `consumption_records` for minute-based billing
- Minute packages (`minute_packages`) for one-time purchases

#### Payment Processing
- Stripe webhooks processed and logged in `stripe_webhook_events`
- Payment methods stored securely (Stripe token only)

### Task Processing

#### TTS Jobs
- TTS jobs queued in `tts_jobs` table
- Workers register in `tts_workers` with heartbeat monitoring
- Jobs support parallel processing via sub-segments

#### Background Tasks
- Scheduled tasks defined in `scheduled_tasks`
- Task execution history in `schedule_run_history`

---

## Feature References

Key features that added or modified tables:

| Feature | Tables Added/Modified |
|---------|----------------------|
| F004 | podcasts (caster arrays), casters_ref |
| F048 | podcasts (read_only) |
| F056 | episode_status_mappings |
| F070 | password_reset_tokens, user_sessions (NextAuth) |
| F080 | feedback_submissions |
| F081 | consumption_records |
| F083 | user_podcast_subscriptions, user_episode_views |
| F084 | minute_packages |
| F085 | Multiple TTS provider support |
| F091 | podcasts (landing_page_eligible) |
| F095 | podcasts (description_llm) |
| F105 | casters, casters_ref (profile_pic refactor) |
| F111 | episode_sub_segments (parallel TTS) |
| F113 | content_areas (default_cover_filename) |
| DD-F007 | tts_workers, tts_jobs |

---

## Related Documentation

- **Detailed table documentation**: See `docs/db_datamodel.md` for full column specifications
- **Migration history**: `backend/alembic/versions/`
- **Model source**: `backend/app/models/`
- **Database setup**: `backend/app/core/database.py`
