


I want to develop podforger as an applicatin that can generate configurable podcasts of up to 1 hour that include:
- News feed - Where the AI host of the podcast lists the news gathered from RSS feeds pedifined and not only reads the content but comments on it as well
- Topics - given a selected number of topics a set of podcasters (up to 4) discuss the topics and can provide content from internet queries previously made based on the topics in order to gather context and have source material for the topic discussion.

The main idea is to have this all be done automatically leveraging LLM for the script creation and TTS for the audio creation.

My idea is to have 3 main processes to start:

## RSS Retrieval  
- In this process we get the pre configured RSS sources and retrieve all of the RSS feeds. These feeds will return the feed url, title and description. We need to check the rss_feeds table and get the active feeds where we need to check the last_fetched_date and the fetch_interval_minutes so that we dont overload the server and get baned. 
After retreiving the feeds we will need to store them in the rss_articles table. Check if the URL already exists for the rss_source_id. If it does its a duplicate (feed we have retreived before) and we should not insert the records again and skip it.
Once we insert all of the RSS feed records in the table we will need to go to each URL and retreive the article from the website directly. As scraping is a delicate subject we will need to be careful to not get blocked from the RSS source. MAybe we will need to wait a configured number of seconds before retrieving the next URL for the same source.
For the scraping we should use trafilatura as its an open source pyton lybrary that can help us retreive website content and save us time and effort building a new one that would not be as good.
The parsed and cleaned content would be stored in the "content" field of the rss_articles table to be used by another process.
This process can be executed on a schedule and be done for a single source_id or for all active ones. It can also be manually triggered.

## RSS Classification 
- This is the 2nd process where the main goal is to take all of the feeds eligible for a specific podcast and determine its relevance score for that specific podcast. It all starts in the podcast creation where the user chooses the podcast main area(s). For example it can be a tech podcast, AI, lifestyle, etc. Each of these types the podcast creator selects makes the podcast eligible for a series of RSS feeds based on the rss_areas. However that is not enough to make an article relevant to a podcast. The podcast description, name, interests must all be added to a classification LLM prompt along with the title and description as well as the article content. The LLM will need need to provide a relevance score and that will determine if a given alticle will be present in a specific podcast episode or not. The articles chosen will need to be defined by their date and relevance score with the latests articles be more relevant that another article with a bigger score but older. Also we must allow for a global configuration to define a maximum number of days a news article can have to be eligible for a podcast, otherwise we could be adding too old articles.
Also we need to keep track if and when the article was reported on a episode and use that information to make sure the article is not reported on more than once for a specific podcast.
This classification will need to be done per podcast (podcast_id) and we will need to allow to have configuration to define which LLM model and provider are used for this classification task.

When all alticles are retrieved and classified we can generate a podcast episode, this is the third and more complex process:

## Episode Generation 
- In this process the entire podcast must be generated in mp3 format, we need to keep track of all topics and articles used as we will need to write a description of the podcast and retreive all of the information when the user requests it. All of the individual segments (News, Topics etc) will also have their own mp3 and we will compose them all in the end.
When the episode creation is triggered we need to check if the podcast is active and how its defined. The user will be able to define the total duration of the podcast, if it has a news segment and how long it lasts, if it has a topics segment and how long it lasts. He can also define the order in which they appear on the podcast. He will be given the list of available casters along with their bio for the user to choose which will be the host of the podcast. Casters are the AI personas with specific traits and specializations that are configured in the system and each podcast will have a defined host that reads and comments the news articles and participates and hosts the topics discussions. There can be up to 4 casters in a topics discussion and they need to be presented by the host.
When the user configures all of the details of the podcast he can either schedule its execution or trigger it manually. Either way, when the time comes to process this Episode Generation process is triggered and will read all of the podcast configuration details and will do:
- Select all the articles for the episode: for this will need to take a look at the duration of the news segment and calculate how many articles are needed based also on a configured news presentation duration in seconds. After getting the number of articles needed the process will get them from the already classified rss articles. Each article is then sent to an LLM to write a script to present it in the podcast. At the end of this step we should know by looking at the database tables how many articles will be in the episode and what is their script. 
# IMPORTANT:  All of the LLM prompts will need to be stored in the database and be the same for all podcasts and inject podcast specific information to make the LLM execution relevant for the specific podcast
- Define the episode topics: First the process will need to define the number of topics needed as that will need to be defined by the podcast creator and if not a default value should be used. There is also a minimum number of minutes a topic needs to be discussed and the user cannot define a number smaller than that by choosing too many topics for too little time.
Once the number of topics is determine the process will:
1) check if there are manual topics scheduled for that day: Manual topics are topics defined by the user and they can be scheduled or not. Scheduled manual topics are the topics with the highest priority and the ones the process should elect first
2) Any manual topic not scheduled but not yet processed in a FIFO approach
3) If no manual topics exist then the system will need to call a LLM, provide the context of the podcast and a list of the last X podcasts topics. The value of X is configured globally in the system. The reason why we provide the list of topics is to make sure the topics generated are not the same nor too similar so we dont get repititions.
Once the topics are selected its time to process them one by one. A topic is processed in the steps below:
a) take the topics and do an online search for it. We will need to implement an API like tavily to perform the search and retreive the X first sites returned. The value of X is configured globally. 
b) Then, for each of these sites we will need to retreive their data and store it so it all gets sent to the LLM for the script generation.
c) Take each of the sites contents retreived and summarize it using an LLM and store the summarization. Also store a 1 sentence description.
d) Take the topic and all the sites retreived send to an LLM so it creates the podcast script. Store the script for later use.
# IMPORTANT: The URL and 1 sentence description will need to be used later when we create the episode full details so we can provide all of the sources we used for the script creation
Do this for each of the topics to be discussed in the podcast when they are all done we will have the scrpits for all of the articles and the topics to be discussed in the podcast. Note that in the topics discussion the casters will need to be identified in the LLM prompt and the script should be a podcast script according to the type of podcast.

With the text part done its time to add the TTS. For now we will be using vibevoice as it allows for 4 podcasters at the same time, the quality is very good but currently only works in English so at some point we may want to change it but for now vibevoice is what we will use.

TTS: We will need to create each block of the podcast individually but we will need to normalize it all when we compose the final file.

For the podcast audio we will need to start with the greetings part identifying the podcast and the episode number and give a highlight of what will be discussed in the topics and 1 or 2 news headlines. Between the news and topics segments an "intermission" should be created to link both segments and a finalization of the podcast also needs to be done. 
Similar to the news and topics, the script for these segments will need to be created by an LLM and the audio done by the TTS. All of these segments should be done using the audio of the podcast host that is pre-existing in wav format and vibevoice has access to it.

In the frontend the user will be able to list all of the podcasts created and see which are in progress and scheduled for future creation. For the podcasts already created the user can pick one from the list and will be able to see all of the individual topics along with the sources used (URL and short description) and also see the entire script for the segment. It will also be possible for the user to only listen to a segment instead of the entire episode that way. 

As for the full podcast episode, the user can configure it to once its done how he wants to receive the alert and in it a small description of the episode should be present along with its number and title:
- Send an alert to the email stating episode is ready with a direct access link
- Post on the users feed on twitter also with a direct access link.
- Publish the episode on youtube in the users channel
- Publish on spotify using the users credentials
- (possibly other future methods)

There is yet another process that will need to be designed that is some kind of schedular and orchestrator that will launch all of the processes to get the RSS, classify them and launch a specific podcast creation process. This main orchestrator will need to do all of this without the need of any user input but for maintenance it will need to be turned on or off.

There are another 2 topics that i dont know much about but will also need to be taken care of: 

- User authentication: We need to allow for user signup, maintenance, etc. All the standard user setting and every API execution will need to be authenticated and verified so the user only has access to specific APIs, for example a standard user cannot access any of the admin tools. Each user will have its own role and specific data he can access and APIs he can run. Also he can only access the podcasts he created or public podcasts. He cannot make any changes to other users podcasts.

- Payments process: Monitization will need to be done otherwise the service cant be up for long and revenue will need to be a part of the process. We will need to setup a 3rd party payment process to allow the user to create podcasts etc. Currently i am thinking of a monthly subscription fee that allow the user a certain number of minutes of podcast generation. These credits can be increased by using an upper tier MRC or a-la-carte minutes purchase. While the entire process is not yet defined the need for one is set and we will need to implement this part as well.

## Below are some random requirements that we will need to also take into account:

- prompt injection: We need to take measures to mitigate prompt injection and bad actors. A flagged promp injection attack would need to generate an alert to the admin and the user be temporarly blocked from setting up any podcasts and their current podcasts halted for execution.
- Security and data privacy: these should be major concerns that we should take into account and design taking that into consideration
- manual topic: When creating a manual topic the user must write a title (small enough to use in search) and also provide a way to write free text from user to be taken into account while creating the script. This text must be validated not to have any prompt injection attack nor any inflamatory, derrogative, violent content. If it does the podcast cannot be setup nor created and a record in a audit table should be created to keep track of the specific user flags raised as well as have a global view of this issue.
- Initially podforger was designed to be a microservice application but the complexity was so great that it became impossible for a single developer to handle so a new approach was needed and now we need to try and make podforger much simpler and easier to maintain. If it ever needs to grow it will happen organicaly and over time. For now the priority is fast implementation with easy processes and use existing librabries and frameworks that add value without adding too much complexity and making the system too big
- All the tools and libraries that we add inside podforger must be open source and allow for us to be able to monitize podforger without having the risk of licencing issues.
- A user defines their location and the schedule for their podcast execution must take into account their location and use their local time to trigger the episodes as planned.

