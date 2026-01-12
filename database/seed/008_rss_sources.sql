-- ============================================================================
-- 008_rss_sources.sql - RSS Feed Sources
-- ============================================================================
-- Purpose: Seeds the rss_sources table with curated RSS feeds for each content area
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: rss_sources table must exist (from migrations)
-- Note: Feeds validated January 2026. Some use redirects (301/302) - HTTP client must follow.
-- Version: 3.0 - Go-live configuration with 110 feeds across 11 content areas (10 per area)
-- ============================================================================

-- Clear existing RSS sources for clean re-seed
DELETE FROM content_area_rss_sources;
DELETE FROM rss_sources;

-- ============================================================================
-- Society & Culture Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('The Atlantic - Ideas', '{"society","culture","essays","philosophy"}', 'https://www.theatlantic.com/feed/channel/ideas/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Essays on society and cultural issues', 'society-culture', CURRENT_DATE),
    ('Psychology Today', '{"psychology","behavior","mental health","relationships"}', 'https://www.psychologytoday.com/us/front/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Behavioral and psychological insights', 'society-culture', CURRENT_DATE),
    ('Aeon Essays', '{"philosophy","culture","ideas","essays"}', 'https://aeon.co/feed.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Philosophy and culture deep dives', 'society-culture', CURRENT_DATE),
    ('The New Yorker - Culture', '{"culture","arts","society","commentary"}', 'https://www.newyorker.com/feed/culture', 360, true, CURRENT_DATE, CURRENT_DATE, 'Cultural commentary and analysis', 'society-culture', CURRENT_DATE),
    ('The Conversation', '{"academic","research","society","analysis"}', 'https://theconversation.com/us/articles.atom', 360, true, CURRENT_DATE, CURRENT_DATE, 'Academic perspectives on current issues', 'society-culture', CURRENT_DATE),
    -- Additional feeds
    ('Vox - Culture', '{"culture","society","trends","analysis"}', 'https://www.vox.com/rss/culture/index.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Cultural analysis and explainers', 'society-culture', CURRENT_DATE),
    ('Slate', '{"society","politics","culture","commentary"}', 'https://slate.com/feeds/all.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'News, politics, and culture commentary', 'society-culture', CURRENT_DATE),
    ('The Guardian - Society', '{"society","social issues","community","UK"}', 'https://www.theguardian.com/society/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Social issues and community stories', 'society-culture', CURRENT_DATE),
    ('Longreads', '{"essays","longform","storytelling","culture"}', 'https://longreads.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Curated longform storytelling', 'society-culture', CURRENT_DATE),
    ('The Marginalian', '{"ideas","philosophy","creativity","wisdom"}', 'https://www.themarginalian.org/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Ideas at intersection of art, science, philosophy', 'society-culture', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Health & Wellness Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Medical News Today', '{"medical","health","research","wellness"}', 'https://www.medicalnewstoday.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Medical news and research insights', 'health-wellness', CURRENT_DATE),
    ('Healthline Health', '{"health","wellness","nutrition","fitness"}', 'https://www.healthline.com/health/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Health and wellness content', 'health-wellness', CURRENT_DATE),
    ('Mayo Clinic', '{"medical","research","clinical","health"}', 'https://newsnetwork.mayoclinic.org/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Clinical research and health updates', 'health-wellness', CURRENT_DATE),
    ('CDC Newsroom', '{"public health","disease","prevention","policy"}', 'https://tools.cdc.gov/podcasts/feed.asp?feedid=183', 720, true, CURRENT_DATE, CURRENT_DATE, 'Public health updates and guidance', 'health-wellness', CURRENT_DATE),
    ('Everyday Health', '{"wellness","lifestyle","health tips","nutrition"}', 'https://www.everydayhealth.com/rss/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Practical wellness and health content', 'health-wellness', CURRENT_DATE),
    -- Additional feeds
    ('Harvard Health Blog', '{"medical","research","Harvard","evidence-based"}', 'https://www.health.harvard.edu/blog/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Evidence-based health from Harvard Medical School', 'health-wellness', CURRENT_DATE),
    ('WebMD', '{"health","symptoms","conditions","treatments"}', 'https://rssfeeds.webmd.com/rss/rss.aspx?RSSSource=RSS_PUBLIC', 360, true, CURRENT_DATE, CURRENT_DATE, 'Health information and medical news', 'health-wellness', CURRENT_DATE),
    ('Verywell Health', '{"health","wellness","medical","conditions"}', 'https://www.verywellhealth.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Expert-reviewed health information', 'health-wellness', CURRENT_DATE),
    ('NIH News', '{"research","NIH","medical research","science"}', 'https://www.nih.gov/news-events/news-releases/feed', 720, true, CURRENT_DATE, CURRENT_DATE, 'National Institutes of Health research news', 'health-wellness', CURRENT_DATE),
    ('Vox - Health', '{"health","policy","wellness","explainers"}', 'https://www.vox.com/rss/health/index.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Health policy and wellness explainers', 'health-wellness', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Science & Discovery Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Nature News', '{"science","research","discovery","biology"}', 'https://www.nature.com/nature.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Scientific research and breakthroughs', 'science-discovery', CURRENT_DATE),
    ('Science Daily', '{"science","discovery","research","technology"}', 'https://www.sciencedaily.com/rss/all.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Science news and discoveries', 'science-discovery', CURRENT_DATE),
    ('NASA', '{"space","astronomy","exploration","technology"}', 'https://www.nasa.gov/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Space exploration and astronomy', 'science-discovery', CURRENT_DATE),
    ('Quanta Magazine', '{"physics","mathematics","biology","computer science"}', 'https://www.quantamagazine.org/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Deep dives into math and physics', 'science-discovery', CURRENT_DATE),
    ('New Scientist', '{"science","technology","environment","health"}', 'https://www.newscientist.com/feed/home/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Accessible science reporting', 'science-discovery', CURRENT_DATE),
    -- Additional feeds
    ('Scientific American', '{"science","technology","health","environment"}', 'http://rss.sciam.com/ScientificAmerican-Global', 360, true, CURRENT_DATE, CURRENT_DATE, 'Science and technology for general audiences', 'science-discovery', CURRENT_DATE),
    ('Live Science', '{"science","discovery","nature","technology"}', 'https://www.livescience.com/feeds/all', 360, true, CURRENT_DATE, CURRENT_DATE, 'Science news and discoveries explained', 'science-discovery', CURRENT_DATE),
    ('Phys.org', '{"physics","science","technology","research"}', 'https://phys.org/rss-feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Physics, science and technology news', 'science-discovery', CURRENT_DATE),
    ('Smithsonian Science', '{"science","nature","research","discovery"}', 'https://www.smithsonianmag.com/rss/science-nature/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Science and nature from Smithsonian', 'science-discovery', CURRENT_DATE),
    ('Popular Science', '{"science","technology","DIY","gadgets"}', 'https://www.popsci.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Science and tech for curious minds', 'science-discovery', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- History & Ideas Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('History.com', '{"history","events","civilization","culture"}', 'https://www.history.com/news/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Historical events and analysis', 'history-ideas', CURRENT_DATE),
    ('Smithsonian Magazine - History', '{"history","museums","culture","artifacts"}', 'https://www.smithsonianmag.com/rss/history/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Historical features and discoveries', 'history-ideas', CURRENT_DATE),
    ('Philosophy Now', '{"philosophy","ethics","ideas","thinkers"}', 'https://philosophynow.org/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Philosophical discourse and analysis', 'history-ideas', CURRENT_DATE),
    ('JSTOR Daily', '{"academic","research","history","analysis"}', 'https://daily.jstor.org/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Academic insights and historical research', 'history-ideas', CURRENT_DATE),
    ('History Extra', '{"history","BBC","documentaries","events"}', 'https://www.historyextra.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'BBC History magazine content', 'history-ideas', CURRENT_DATE),
    -- Additional feeds
    ('History Today', '{"history","analysis","world history","culture"}', 'https://www.historytoday.com/feed/rss.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Serious history magazine coverage', 'history-ideas', CURRENT_DATE),
    ('Atlas Obscura', '{"exploration","history","travel","curiosities"}', 'https://www.atlasobscura.com/feeds/latest', 360, true, CURRENT_DATE, CURRENT_DATE, 'Hidden wonders and curious places', 'history-ideas', CURRENT_DATE),
    ('World History Encyclopedia', '{"ancient history","civilizations","archaeology","culture"}', 'https://www.worldhistory.org/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Ancient and world history education', 'history-ideas', CURRENT_DATE),
    ('RealClearHistory', '{"history","analysis","perspectives","events"}', 'https://www.realclearhistory.com/rss/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Curated history articles and analysis', 'history-ideas', CURRENT_DATE),
    ('The History Blog', '{"archaeology","artifacts","discoveries","ancient"}', 'https://www.thehistoryblog.com/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Archaeological discoveries and history news', 'history-ideas', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Business & Career Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Fast Company', '{"business","innovation","leadership","technology"}', 'https://www.fastcompany.com/latest/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Business innovation and leadership', 'business-career', CURRENT_DATE),
    ('Inc.com', '{"entrepreneurship","startups","leadership","growth"}', 'https://www.inc.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Entrepreneurship and business growth', 'business-career', CURRENT_DATE),
    ('Entrepreneur', '{"startups","business","entrepreneurship","advice"}', 'https://www.entrepreneur.com/latest.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Startup advice and business insights', 'business-career', CURRENT_DATE),
    ('MIT Sloan Management Review', '{"management","strategy","leadership","research"}', 'https://sloanreview.mit.edu/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Management research and insights', 'business-career', CURRENT_DATE),
    ('Business Insider', '{"business","markets","technology","career"}', 'https://www.businessinsider.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Business news and analysis', 'business-career', CURRENT_DATE),
    -- Additional feeds
    ('Harvard Business Review', '{"management","leadership","strategy","careers"}', 'https://feeds.hbr.org/harvardbusiness', 360, true, CURRENT_DATE, CURRENT_DATE, 'World-leading business and management insights', 'business-career', CURRENT_DATE),
    ('Forbes', '{"business","billionaires","entrepreneurs","investing"}', 'https://www.forbes.com/business/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Business news and entrepreneur profiles', 'business-career', CURRENT_DATE),
    ('Quartz', '{"business","economics","global","innovation"}', 'https://qz.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Global business and economics', 'business-career', CURRENT_DATE),
    ('Strategy+Business', '{"strategy","management","leadership","consulting"}', 'https://www.strategy-business.com/rss/rss.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Strategic management and business insights', 'business-career', CURRENT_DATE),
    ('The Economist - Business', '{"business","economics","global","analysis"}', 'https://www.economist.com/business/rss.xml', 720, true, CURRENT_DATE, CURRENT_DATE, 'Global business analysis from The Economist', 'business-career', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Finance & Investing Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('MarketWatch', '{"markets","stocks","investing","economy"}', 'https://feeds.marketwatch.com/marketwatch/topstories/', 180, true, CURRENT_DATE, CURRENT_DATE, 'Market news and analysis', 'finance-investing', CURRENT_DATE),
    ('NerdWallet', '{"personal finance","credit","banking","saving"}', 'https://www.nerdwallet.com/blog/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Personal finance education', 'finance-investing', CURRENT_DATE),
    ('Kiplinger', '{"investing","retirement","taxes","wealth"}', 'https://www.kiplinger.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Investment and retirement advice', 'finance-investing', CURRENT_DATE),
    ('Money', '{"personal finance","budgeting","saving","investing"}', 'https://money.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Financial education and tips', 'finance-investing', CURRENT_DATE),
    ('Yahoo Finance', '{"markets","stocks","economy","business"}', 'https://finance.yahoo.com/rss/', 180, true, CURRENT_DATE, CURRENT_DATE, 'Market updates and financial news', 'finance-investing', CURRENT_DATE),
    -- Additional feeds
    ('CNBC', '{"markets","stocks","economy","business"}', 'https://www.cnbc.com/id/10000664/device/rss/rss.html', 180, true, CURRENT_DATE, CURRENT_DATE, 'Financial markets and business news', 'finance-investing', CURRENT_DATE),
    ('The Motley Fool', '{"investing","stocks","retirement","education"}', 'https://www.fool.com/feeds/index.aspx', 360, true, CURRENT_DATE, CURRENT_DATE, 'Stock investing education and analysis', 'finance-investing', CURRENT_DATE),
    ('Investopedia', '{"investing","education","finance","markets"}', 'https://www.investopedia.com/feedbuilder/feed/getfeed?feedName=rss_headline', 360, true, CURRENT_DATE, CURRENT_DATE, 'Financial education and market insights', 'finance-investing', CURRENT_DATE),
    ('Seeking Alpha', '{"stocks","investing","analysis","markets"}', 'https://seekingalpha.com/feed.xml', 180, true, CURRENT_DATE, CURRENT_DATE, 'Crowdsourced stock analysis', 'finance-investing', CURRENT_DATE),
    ('Morningstar', '{"investing","funds","ETFs","analysis"}', 'https://www.morningstar.com/rss/all.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Independent investment research', 'finance-investing', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Technology & AI Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Ars Technica', '{"tech analysis","science","security","policy"}', 'https://feeds.arstechnica.com/arstechnica/index', 360, true, CURRENT_DATE, CURRENT_DATE, 'In-depth tech analysis', 'technology-ai', CURRENT_DATE),
    ('The Verge', '{"consumer tech","culture","gadgets","software"}', 'https://www.theverge.com/rss/index.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Tech news and culture', 'technology-ai', CURRENT_DATE),
    ('Wired', '{"technology","science","culture","AI"}', 'https://www.wired.com/feed/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Tech and culture coverage', 'technology-ai', CURRENT_DATE),
    ('MIT Technology Review', '{"AI","innovation","emerging tech","research"}', 'https://www.technologyreview.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Emerging technology and innovation', 'technology-ai', CURRENT_DATE),
    ('TechCrunch', '{"startup","tech news","venture capital","AI"}', 'https://techcrunch.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Startup and tech industry news', 'technology-ai', CURRENT_DATE),
    -- Additional feeds
    ('Engadget', '{"gadgets","consumer electronics","reviews","tech"}', 'https://www.engadget.com/rss.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Consumer electronics and gadget news', 'technology-ai', CURRENT_DATE),
    ('VentureBeat', '{"AI","machine learning","enterprise tech","startups"}', 'https://venturebeat.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'AI and enterprise technology coverage', 'technology-ai', CURRENT_DATE),
    ('IEEE Spectrum', '{"engineering","technology","innovation","research"}', 'https://spectrum.ieee.org/feeds/feed.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Engineering and technology from IEEE', 'technology-ai', CURRENT_DATE),
    ('ZDNet', '{"enterprise tech","software","security","cloud"}', 'https://www.zdnet.com/rss.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Enterprise technology and business IT', 'technology-ai', CURRENT_DATE),
    ('The Next Web', '{"tech startups","AI","innovation","digital"}', 'https://thenextweb.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Tech startups and digital innovation', 'technology-ai', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Lifestyle & Hobbies Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Apartment Therapy', '{"home","design","interior","organization"}', 'https://www.apartmenttherapy.com/main.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Home and interior design', 'lifestyle-hobbies', CURRENT_DATE),
    ('The Kitchn', '{"cooking","recipes","kitchen","food"}', 'https://www.thekitchn.com/main.rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Cooking and kitchen inspiration', 'lifestyle-hobbies', CURRENT_DATE),
    ('Gardenista', '{"gardening","plants","outdoor","landscaping"}', 'https://www.gardenista.com/rss/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Gardening and outdoor living', 'lifestyle-hobbies', CURRENT_DATE),
    ('This Old House', '{"DIY","renovation","home improvement","projects"}', 'https://www.thisoldhouse.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'DIY and home improvement', 'lifestyle-hobbies', CURRENT_DATE),
    ('Travel + Leisure', '{"travel","destinations","hotels","experiences"}', 'https://www.travelandleisure.com/feeds/all', 360, true, CURRENT_DATE, CURRENT_DATE, 'Travel destinations and tips', 'lifestyle-hobbies', CURRENT_DATE),
    -- Additional feeds
    ('Bon Appetit', '{"cooking","recipes","food culture","restaurants"}', 'https://www.bonappetit.com/feed/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Food culture and recipes', 'lifestyle-hobbies', CURRENT_DATE),
    ('Serious Eats', '{"cooking","recipes","technique","food science"}', 'https://www.seriouseats.com/rss/all', 360, true, CURRENT_DATE, CURRENT_DATE, 'Science-based cooking and recipes', 'lifestyle-hobbies', CURRENT_DATE),
    ('Real Simple', '{"home","organization","lifestyle","simplicity"}', 'https://www.realsimple.com/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Simplified home and lifestyle tips', 'lifestyle-hobbies', CURRENT_DATE),
    ('Lonely Planet', '{"travel","destinations","adventure","culture"}', 'https://www.lonelyplanet.com/feed.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Global travel guides and inspiration', 'lifestyle-hobbies', CURRENT_DATE),
    ('Eater', '{"food","restaurants","dining","food news"}', 'https://www.eater.com/rss/index.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Restaurant news and food culture', 'lifestyle-hobbies', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Parenting & Family Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Fatherly', '{"parenting","dads","family","children"}', 'https://www.fatherly.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Parenting from dad perspective', 'parenting-family', CURRENT_DATE),
    ('Child Mind Institute', '{"child psychology","mental health","development","education"}', 'https://childmind.org/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Child psychology and development', 'parenting-family', CURRENT_DATE),
    ('Romper', '{"parenting","modern family","children","motherhood"}', 'https://www.romper.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Modern parenting perspectives', 'parenting-family', CURRENT_DATE),
    ('BabyCenter', '{"baby","toddler","pregnancy","development"}', 'https://www.babycenter.com/rss/all.xml', 360, true, CURRENT_DATE, CURRENT_DATE, 'Baby and toddler care', 'parenting-family', CURRENT_DATE),
    ('Parenting Science', '{"research","child development","education","psychology"}', 'https://www.parentingscience.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Research-based parenting insights', 'parenting-family', CURRENT_DATE),
    -- Additional feeds
    ('Scary Mommy', '{"parenting","motherhood","humor","family"}', 'https://www.scarymommy.com/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Real talk about motherhood', 'parenting-family', CURRENT_DATE),
    ('Today''s Parent', '{"parenting","family","children","Canadian"}', 'https://www.todaysparent.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Canadian parenting magazine', 'parenting-family', CURRENT_DATE),
    ('Motherly', '{"motherhood","parenting","wellness","career"}', 'https://www.mother.ly/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Modern motherhood community', 'parenting-family', CURRENT_DATE),
    ('A Mighty Girl', '{"girls","empowerment","books","education"}', 'https://www.amightygirl.com/blog/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Empowering content for raising girls', 'parenting-family', CURRENT_DATE),
    ('Parents', '{"parenting","family","children","health"}', 'https://www.parents.com/syndication/rss/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Family and parenting magazine', 'parenting-family', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Arts & Creativity Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Artnet News', '{"art","galleries","artists","market"}', 'https://news.artnet.com/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Art world news and analysis', 'arts-creativity', CURRENT_DATE),
    ('Creative Bloq', '{"design","creativity","digital art","tutorials"}', 'https://www.creativebloq.com/feed', 360, true, CURRENT_DATE, CURRENT_DATE, 'Design and creative inspiration', 'arts-creativity', CURRENT_DATE),
    ('Pitchfork', '{"music","reviews","artists","albums"}', 'https://pitchfork.com/feed/feed-news/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Music news and reviews', 'arts-creativity', CURRENT_DATE),
    ('Variety', '{"entertainment","film","TV","industry"}', 'https://variety.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Entertainment industry news', 'arts-creativity', CURRENT_DATE),
    ('Design Observer', '{"design thinking","visual culture","criticism","ideas"}', 'https://designobserver.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Design criticism and thinking', 'arts-creativity', CURRENT_DATE),
    -- Additional feeds
    ('Hyperallergic', '{"art","culture","criticism","contemporary"}', 'https://hyperallergic.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Serious art criticism and culture', 'arts-creativity', CURRENT_DATE),
    ('Colossal', '{"art","design","creativity","visual"}', 'https://www.thisiscolossal.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Art, design, and visual culture', 'arts-creativity', CURRENT_DATE),
    ('Rolling Stone - Music', '{"music","artists","albums","culture"}', 'https://www.rollingstone.com/music/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Music news from Rolling Stone', 'arts-creativity', CURRENT_DATE),
    ('IndieWire', '{"film","TV","independent","reviews"}', 'https://www.indiewire.com/feed/', 360, true, CURRENT_DATE, CURRENT_DATE, 'Independent film and TV coverage', 'arts-creativity', CURRENT_DATE),
    ('The Guardian - Art and Design', '{"art","design","exhibitions","culture"}', 'https://www.theguardian.com/artanddesign/rss', 360, true, CURRENT_DATE, CURRENT_DATE, 'Art and design from The Guardian', 'arts-creativity', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- News & Current Events Feeds (10)
-- ============================================================================
INSERT INTO rss_sources (rss_name, rss_areas, feed_url, fetch_interval_minutes, is_active, created_date, last_fetched_date, description, category, updated_at)
VALUES
    ('Reuters Top News', '{"world news","politics","business","breaking"}', 'https://feeds.reuters.com/reuters/topNews', 60, true, CURRENT_DATE, CURRENT_DATE, 'Global breaking news', 'news-current-events', CURRENT_DATE),
    ('BBC World', '{"international","world","politics","analysis"}', 'https://feeds.bbci.co.uk/news/world/rss.xml', 60, true, CURRENT_DATE, CURRENT_DATE, 'International news coverage', 'news-current-events', CURRENT_DATE),
    ('NPR News', '{"US news","world","politics","culture"}', 'https://feeds.npr.org/1001/rss.xml', 60, true, CURRENT_DATE, CURRENT_DATE, 'US and world news', 'news-current-events', CURRENT_DATE),
    ('The Guardian World', '{"world","politics","international","analysis"}', 'https://www.theguardian.com/world/rss', 60, true, CURRENT_DATE, CURRENT_DATE, 'Global news and analysis', 'news-current-events', CURRENT_DATE),
    ('Foreign Affairs', '{"foreign policy","analysis","international relations","geopolitics"}', 'https://www.foreignaffairs.com/rss.xml', 720, true, CURRENT_DATE, CURRENT_DATE, 'In-depth policy analysis', 'news-current-events', CURRENT_DATE),
    -- Additional feeds
    ('Al Jazeera', '{"international","Middle East","world","analysis"}', 'https://www.aljazeera.com/xml/rss/all.xml', 60, true, CURRENT_DATE, CURRENT_DATE, 'International news from Al Jazeera', 'news-current-events', CURRENT_DATE),
    ('AP News', '{"breaking news","US","world","politics"}', 'https://apnews.com/index.rss', 60, true, CURRENT_DATE, CURRENT_DATE, 'Breaking news from Associated Press', 'news-current-events', CURRENT_DATE),
    ('PBS NewsHour', '{"US news","analysis","politics","investigations"}', 'https://www.pbs.org/newshour/feeds/rss/headlines', 60, true, CURRENT_DATE, CURRENT_DATE, 'In-depth news analysis from PBS', 'news-current-events', CURRENT_DATE),
    ('Politico', '{"politics","policy","US","Washington"}', 'https://www.politico.com/rss/politicopicks.xml', 60, true, CURRENT_DATE, CURRENT_DATE, 'US politics and policy', 'news-current-events', CURRENT_DATE),
    ('The Economist', '{"world","business","finance","analysis"}', 'https://www.economist.com/the-world-this-week/rss.xml', 720, true, CURRENT_DATE, CURRENT_DATE, 'Global analysis from The Economist', 'news-current-events', CURRENT_DATE)
ON CONFLICT (feed_url) DO UPDATE SET
    rss_name = EXCLUDED.rss_name,
    rss_areas = EXCLUDED.rss_areas,
    fetch_interval_minutes = EXCLUDED.fetch_interval_minutes,
    is_active = EXCLUDED.is_active,
    description = EXCLUDED.description,
    category = EXCLUDED.category,
    updated_at = CURRENT_DATE;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT category, COUNT(*) as feed_count FROM rss_sources GROUP BY category ORDER BY category;
