# Techniques

ai-agents.agents.agent-harness | Agent harness | A harness coordinates model calls, state, tools and stop conditions. | plan test repair loop deepagents runtime
ai-agents.agents.custom-skill-authoring | Custom skill authoring | A skill captures a repeatable procedure with explicit triggers. | create my own skill contribute template
ai-agents.agents.human-approval-gate | Human approval gate | Stop the agent before actions that are hard to undo. | agent asks before deleting, human in the loop, approve ai actions
ai-agents.context.batched-context-edits | Batched context edits | Clean up old context rarely and in large steps, because each change breaks the cache. | clearing context made it more expensive, when to compact the conversation
ai-agents.context.code-execution-with-tools | Code between tools | Let the agent write a small program that calls tools and returns only the result. | large data passes through the model, process many rows with an agent
ai-agents.context.compact-tabular-data | Compact tables | Send many similar records as a table instead of JSON that repeats every field name. | json too large for prompt, csv or json for ai
ai-agents.context.concise-output | Shorten the answer, not the question | Ask for brief answers, but keep your own instructions complete. | ai answers are too long, caveman prompt, save output tokens
ai-agents.context.effort-and-model-routing | Effort and model routing | Use lower effort or a smaller model for easy work, and choose before the session starts. | which model for simple tasks, use cheaper model, reasoning effort setting
ai-agents.context.fresh-session | One task per session | Start a new session for each task and carry over a short note. | ai gets worse in long chat, when to start a new chat, long conversation slow
ai-agents.context.observation-masking | Observation masking | Replace old tool results with a short note and keep the decisions. | old tool results fill context, remove old file contents from history
ai-agents.context.on-demand-tool-loading | On-demand tool loading | Let the agent search for a tool instead of describing all tools in every request. | too many mcp servers, mcp uses too much context, agent picks the wrong tool
ai-agents.context.progressive-disclosure | Progressive disclosure | Show an agent a short index first and details only on request. | too many instructions, large claude.md, skill too long
ai-agents.context.short-instruction-files | Short instruction files | Keep AGENTS.md or CLAUDE.md to rules that the agent cannot find out itself. | agents.md too long, claude.md best practice, agent ignores my rules
ai-agents.context.stable-prompt-prefix | Stable prompt prefix | Keep the start of every request identical so that the provider can reuse it at a lower price. | prompt cache not working, cache hit rate low, cached tokens zero
ai-agents.context.subagent-isolation | Isolated helpers | Send reading and searching to a helper that returns only a short finding. | research fills main conversation, split work between agents
ai-agents.context.symbol-level-retrieval | Symbol-level retrieval | Ask for one function and its callers instead of reading whole files. | agent reads whole files, find function without reading everything
ai-agents.context.token-budgeting | Token budgeting | Give the assistant only what the current step needs. | my ai agent consumes too many tokens, reduce token usage, context window full, ai cost too high
ai-agents.context.tool-output-filtering | Filter tool output | Cut logs and command output down to the useful lines before the model reads them. | long log fills context, test output too long, terminal output too many tokens
ai-agents.evaluation.prompt-regression-evaluation | Prompt regression evaluation | A fixed example set helps isolate behavior changes. | model changed prompt quality benchmark
ai-agents.evaluation.whole-session-cost | Measure whole sessions | Compare the cost per finished task, not the size of one answer. | does this token saver work, compare agent cost, measure token savings
ai-agents.hugging-face.dataset-discovery | Dataset discovery | Dataset cards describe provenance and intended use. | hf datasets, find a dataset, huggingface datasets hf corpus training
ai-agents.hugging-face.hugging-face-skills | Hugging Face skills | A collection of agent instructions for Hub workflows. | huggingface agent skills hf integration
ai-agents.hugging-face.model-discovery | Model discovery | A model card describes intended use, requirements and limits. | huggingface models hf inference local weights
ai-agents.hugging-face.spaces-discovery | Spaces discovery | Spaces can showcase interactive model demos. | huggingface spaces demo hf playground
ai-agents.local.quantization | Quantization | Store model weights with fewer bits so a model fits in less memory. | gguf q4, run big model on small computer, 4 bit model, model too big for my gpu
ai-agents.retrieval.retrieval-augmented-generation | Retrieval-augmented generation | Find relevant passages first, then answer from them. | rag, chat with my documents, chatbot knows my data, ai hallucinates
ai-agents.safety.prompt-injection-isolation | Prompt injection isolation | Treat text from outside as data and limit what the agent can do after reading it. | prompt injection, agent tricked by website, secure ai agent, llm security
business.finance.break-even | Break-even point | How many sales pay all costs. | how many do I need to sell, when will I make profit, is my price high enough
business.finance.cash-flow-forecast | A cash forecast you can defend | Build it from things you can count, and show a normal, bad and very bad case. | financial projection for bank loan, three year forecast, cash flow plan, business plan numbers
business.finance.getting-paid-on-time | Getting invoices paid | Clear terms, fast invoices and a fixed order of reminders. | customers pay late, unpaid invoices, chase payment
business.finance.unit-economics | Unit economics | Per-unit contribution reveals key cost drivers. | startup pricing margin cost
business.operations.lending-and-stock-tracker | Tracking things that go out and come back | Give each item its own number and one current state, and block dates before promising. | double booked my equipment, track rental items, who has which item, inventory on phone
business.operations.one-change-at-a-time | Modernizing a small firm step by step | Change the inside first and keep the door that customers use. | old family business go digital, still use fax and paper, staff do not want new software
business.operations.process-map | Drawing how work really flows | Follow one real order from start to end and mark waiting, double typing and mistakes. | we type everything twice, improve our office process, where do we lose time
business.operations.reorder-point | When to order again | Order when stock falls to what you sell during delivery plus a reserve. | run out of stock, too much stock, how much to order
business.operations.simple-customer-ledger | One ledger for repeat customers | One row for each customer and day settles what was delivered, paused and paid. | monthly billing dispute, customers pause their order, milk or tiffin account, track deliveries and payments
business.operations.standard-procedure | A work instruction people use | One page, written by the person who does it, tested by someone new. | write down how we do things, training new employees, only one person knows how
business.people.structured-interview | Structured job interview | Ask everyone the same questions and score before you talk about them. | hire my first employee, interview questions, how to choose a candidate
business.strategy.customer-choice | Choosing which customers to serve | Compare groups by need, money, reach and joy, and pick one to start. | who is my target customer, we try to sell to everyone, find a niche
business.strategy.questions-for-a-contract | Reading a contract before signing | Find money, duties, ending and risk, then take the open points to a lawyer. | check a contract, freelance agreement, what should I look for before signing
creative.animation.code-made-animation | Animation made with code | Let an agent write a scene as code, so that a change edits one line instead of generating a new video. | make animation without ai video credits, deterministic video, three.js video
creative.animation.limited-animation | Limited animation | Selected parts move while other layers hold. | held poses anime timing smear
creative.architecture.two-point-perspective | Two-point perspective | A level view keeps vertical edges parallel. | building verticals lean interior render
creative.audio.dialogue-ducking | Dialogue ducking | Background level drops while speech is present. | music too loud voice podcast
creative.audio.gain-staging | Gain staging | Set a healthy level at every step, from microphone to export, so nothing hisses or clips. | recording too quiet, hiss when I turn it up, microphone level
creative.audio.recording-cleanup | Cleaning up a bad recording | Remove hum, noise and echo in small steps, in the right order. | hum in my recording, background noise in interview, echo in voice recording, sounds like a bathroom
creative.audio.room-treatment | Treating a small recording room | Soft, thick material near the voice does more than an expensive microphone. | room echo when recording, record voice at home, closet recording
creative.audio.sound-design-layers | Sound design layers | Build a scene from ambience, specific effects and music, in that order. | video needs sound, sfx for video, add ambience
creative.audio.voice-processing-chain | Voice processing chain | One saved order of effects that makes every voice recording sound alike. | podcast sounds amateur, same sound every episode, voice over settings
creative.cinematography.blocking | Blocking | Plan where people stand and move in relation to the camera. | actors positions, scene feels static, where should characters stand
creative.cinematography.color-grading | Color grading | Correct shots to match first, then add one overall look. | color correction, film look, teal and orange, video colors look different
creative.cinematography.dolly-zoom | Dolly zoom | Camera travel and opposing focal length changes preserve subject size while perspective shifts. | background moves while the subject stays the same size, zolly, vertigo shot, jaws shot
creative.cinematography.rack-focus | Rack focus | Focus moves between subjects within one shot. | blur shift foreground background focus change
creative.cinematography.screen-direction | Screen direction | Keep movement and eye lines on a consistent side of the frame. | 180 degree rule, people look the wrong way, confusing cuts, crossing the line
creative.cinematography.shot-reverse-shot | Shot reverse shot | Cut between two people in matching frames during a conversation. | film a conversation, dialogue scene, over the shoulder
creative.cinematography.storyboarding | Storyboarding | Draw or generate one frame per shot before producing anything. | shot list, plan a video, storyboard for ad, create a cinematic product commercial
creative.cinematography.tracking-shot | Tracking shot | Move the camera with the subject. | follow character, camera follows person, gimbal shot
creative.fashion.garment-continuity | Garment continuity | Seams and construction landmarks stay stable across views. | clothes outfit consistent folds
creative.illustration.gouache | Gouache | Opaque paint forms broad shapes with visible dry edges. | matte paint storybook handmade cozy art style
creative.illustration.manga-panel-flow | Manga panel flow | Guide the eye through panels with size, gaps and direction of movement. | manga layout, comic panels, storyboard manga
creative.illustration.watercolor | Watercolor | Describe how water, pigment and paper behave instead of only naming the style. | watercolour, paint wash style, soft painted look
creative.image-generation.character-consistency | Character consistency | Keep the same person or character across many images. | keep same character, same face every image, consistent character, reference based generation
creative.image-generation.composition-control | Composition control | Decide subject size, position and empty space before style. | image is messy, where to put subject, space for text, rule of thirds
creative.image-generation.lens-choice | Lens choice | Use focal length and distance to control perspective and background. | which lens, portrait looks distorted, focal length, blurry background
creative.image-generation.material-roughness | Material roughness | Describe how rough or polished each surface is so light behaves believably. | everything looks like plastic, surfaces look fake, make this product image look realistic, realistic materials
creative.image-generation.motivated-lighting | Motivated lighting | Give every light a visible or believable source. | lighting looks fake, natural light, where should light come from, ai photo looks fake
creative.image-generation.pose-and-structure-control | Pose and structure control | Guide an image with a pose, edge or depth map instead of words. | control pose in ai image, sketch to image, depth map guide, exact layout
creative.image-generation.skin-microtexture | Skin microtexture | Fine detail and coherent light help skin look believable. | my ai image looks plastic, waxy skin, airbrushed portrait, realistic skin
creative.photography.phone-photo-series | A photo series with only a phone | One place, one light and a short list make many pictures that belong together. | good photos with my phone, no stock photos, photos for a small business
creative.product.food-photography | Food photography | Show freshness with side or back light, texture and one clear hero. | make food look good, restaurant menu photo, recipe photo
creative.product.product-hero-shot | Product hero shot | Lighting isolates product shape and label. | ad bottle premium glossy product
creative.product.realistic-product-image | Realistic product image | Combine real scale, material, contact shadow and one light plan. | make this product image look realistic, product looks fake, product photo for shop, product mockup
creative.short-form-video.caption-timing | Caption timing | Show short captions with the speech and keep them on screen long enough to read. | subtitles for reels, captions not synced, auto captions
creative.short-form-video.hook-and-payoff | Hook and payoff | The opening sets a promise the ending delivers. | youtube creator intro retention
creative.short-form-video.kinetic-typography | Kinetic typography | Text motion controls emphasis and reading rhythm. | words pop captions beat lyrics text
creative.short-form-video.match-on-action | Match on action | A cut continues a movement across shots. | cooking reel cut transition bhindi
creative.short-form-video.seamless-loop | Seamless loop | End a clip where it began so it can repeat unnoticed. | loop video, endless reel, perfect loop
creative.short-form-video.visual-pacing | Visual pacing | Change something meaningful before attention drops. | reel retention, people scroll away, video is boring, gaming edit
creative.vfx.volumetric-lighting | Volumetric lighting | Light scattering makes beams visible in a medium. | god rays fog sun light forest
creative.video-generation.believable-physics | Believable physics | Describe weight, contact and consequence instead of only the action. | ai video looks weird, objects float, unnatural motion, natural motion
creative.video-generation.camera-movement-language | Camera movement language | Name one camera move, its speed and its reason. | cinematic camera movement, camera moves, pan tilt dolly orbit, how to describe camera
creative.video-generation.image-to-video | Image to video | Approve a still image first, then animate it with one described movement. | animate a photo, make picture move, video from image
creative.video-generation.temporal-consistency | Temporal consistency | Objects retain identity, shape and position over time. | face changes between frames, video flickers, objects disappear in ai video, video fake flicker morph face changes identity drift
creative.writing.midpoint-turn | Midpoint turn | Something in the middle changes what the story is about, so the second half is not more of the same. | saggy middle, second act problem, readers stop halfway
creative.writing.picture-book-plan | Page plan for an illustrated story | Plan words and pictures together, one spread at a time, before drawing. | write a children's book, kids story with pictures, story for my child
creative.writing.scene-goal-and-conflict | Goal and conflict in each scene | Each scene needs someone who wants something now and someone or something in the way. | scenes feel flat, characters agree too much, story is boring in the middle, script feedback says it drags
creative.writing.story-in-one-sentence | Logline | Who wants what, what stands in the way and what is lost if they fail, in one sentence. | describe my story in one sentence, pitch a film idea, what is my story about
creative.writing.subtext-in-dialogue | Subtext in dialogue | People talk about one thing while they want another. | dialogue sounds fake, characters say exactly what they feel, on the nose dialogue
data-research.causality.ab-test-plan | Planning a fair A/B test | Fix the measure, the size and the end date before you start. | a/b test, which version is better, is the difference real
data-research.causality.before-and-after-with-season | Did the change work, or was it the season? | Compare with the trend and with a similar group that did not change. | was it our change or the season, did the new routine help, before and after comparison, prove it worked without an experiment
data-research.causality.control-chart | Control chart | Shows whether a number really changed or only moves as usual. | is this change just random, number goes up and down every week, track quality over time
data-research.causality.difference-in-differences | Difference in differences | Subtract the change of a group without the measure from the change of the group with it. | compare two shops one changed, effect without randomizing, policy effect
data-research.data-science.cleaning-log | Cleaning data without losing track | Never change the original, and write each correction as a repeatable step. | messy spreadsheet, clean my data, duplicate names in a list
data-research.data-science.group-leakage | Group leakage | Related observations can leak across splits. | ml high accuracy same animal train test
data-research.data-science.larger-than-memory | Data larger than memory on one computer | Read only the needed columns and rows, straight from column files. | pandas runs out of memory, too much data for my laptop, hundreds of millions of rows, spark is too much
data-research.extraction.digitizing-handwritten-records | Digitizing handwritten records | Let software read, but let checks and people decide about doubtful cells. | old handwritten tables to spreadsheet, scan ledgers, digitize old records, historical documents to data
data-research.extraction.permitted-web-extraction | Permitted web extraction | Collect public web data politely and only where it is allowed. | scrape website, collect data from web, web scraping legal
data-research.research-discovery.evidence-matrix | Evidence matrix | Map each claim to evidence and limitations. | papers research compare sources
data-research.research-discovery.quick-literature-review | A quick literature review | Search with written rules, so that others can repeat it. | find studies about, what does research say, summarize papers
data-research.statistics.choosing-a-test | Choosing a statistical test | The question and the kind of data decide, not the name of the test. | which statistical test, thesis statistics, p value, is my analysis right
data-research.statistics.coding-open-answers | Sorting open answers into themes | Read a sample, write clear rules for themes, then let two people check each other. | group text answers by topic, analyze interview answers, thousands of comments
data-research.statistics.survey-design | Questions that give usable answers | Ask about real behaviour, one thing at a time, and try it on five people. | make a survey, questionnaire questions, survey results are useless
data-research.visualization.chart-choice | Chart choice | Choose the chart from the question, not from the look. | which chart to use, data visualization, graph for report
design.accessibility.contrast | Text contrast | Make text stand out enough from its background. | text hard to read, wcag contrast, accessible colors
design.accessibility.keyboard-and-focus | Keyboard and focus | Let people reach and use everything without a mouse. | tab key does not work, focus ring, screen reader, accessible website
design.graphic.brand-basics | A small brand kit | One page with logo use, colours, type, picture style and words. | brand identity for small business, make everything look consistent, brand guidelines
design.graphic.icon-family | An icon family | Shared rules for grid, line, corner and detail make separate icons look related. | make a set of icons, pictograms that match, icons look inconsistent
design.graphic.optical-alignment | Optical alignment | Visual mass may require an offset from geometric center. | logo centered looks off graphic
design.graphic.print-preparation | Preparing a file for print | Size, bleed, resolution and colour must match what the printer asks for. | print my design, blurry when printed, send file to print shop
design.graphic.symbol-comprehension-test | Testing whether signs are understood | Show a symbol without words and ask what it means and what people would do. | do people understand my icon, signs for visitors, wayfinding symbols
design.interaction.form-design | Forms people finish | Ask less, explain errors next to the field and never lose what was typed. | people abandon my form, checkout form is annoying, signup form too long
design.interaction.microinteractions | Microinteractions | Use small responses to confirm an action, show state or prevent mistakes. | my buttons feel lifeless, ui feels static, hover effects, button feedback
design.interaction.shared-element-transition | Shared element transition | A persistent element visually links two screens. | card expands detail screen connected animation
design.interaction.spring-interaction | Spring interaction | A damped return makes a pressed control feel responsive. | my buttons feel lifeless, ui feels dead, button animation, button bounce
design.layout.dashboard-hierarchy | Dashboard hierarchy | Put the decision first, then the evidence, then the detail. | dashboard design, admin panel design, too many charts, data heavy ui
design.layout.responsive-content | Responsive layout | Let content decide where a layout changes, not device names. | mobile layout broken, media queries, responsive website, container queries
design.motion.easing | Easing | Change speed during a movement so it feels natural. | animation feels robotic, ease in ease out, cubic bezier, smooth animation
design.motion.parallax | Parallax | Layers move at distinct rates to suggest depth. | scroll depth slower background website
design.motion.scroll-driven-animation | Scroll-driven animation | Link animation progress to scroll position. | animated landing page, animate on scroll, apple style website, scroll storytelling
design.navigation.command-palette | Command palette | A keyboard launcher exposes indexed actions. | mac windows shortcut quick search
design.presentation.slide-story | A slide deck that makes one argument | Each title states a conclusion, and the titles alone tell the story. | slides are boring, pitch deck feedback, too much text on slides, presentation for my boss
design.research.card-sorting | Card sorting | Let people group and name the content, then build the menu from that. | menu is confusing, organize website content, people cannot find things
design.research.five-person-usability-test | A small usability test | Watch five people try real tasks and stay silent. | do people understand my app, test my website with users, users get lost
design.states.empty-states | Empty states | Use an empty screen to explain what belongs there and offer the first step. | blank screen, no data screen, first use screen
design.states.loading-states | Loading states | Show progress in a way that fits how long the wait is. | skeleton screen, spinner, app feels slow, loading screen
design.systems.color-roles | Color roles | Name colours by job, such as surface, text, action and danger. | color palette for app, dark mode colors, design tokens, which colors
design.systems.distinctive-visual-direction | Distinctive visual direction | Choose a point of view before choosing components. | my ui looks generic, looks ai generated, website looks like template, make ui unique
design.systems.spacing-scale | Spacing scale | Use a small set of distances to show what belongs together. | spacing looks off, padding margin, layout feels crowded, white space
design.systems.type-scale | Type scale | Limit text to a few related sizes with clear jobs. | font sizes, typography looks bad, which font size, text hierarchy
development.data.query-plan-review | Query plan review | Ask the database how it runs a slow query before changing anything. | slow sql, database slow, missing index, explain analyze
development.debugging.bisect-the-change | Finding the change that broke it | Halve the list of changes until one is left. | it worked last week, which commit broke it, started after an update
development.debugging.memory-leak-hunt | Finding a memory leak | Compare memory at two moments under the same load and look at what only grows. | server slow after a few days, restart fixes it, memory keeps growing, gets slower until restart
development.debugging.race-condition | Race condition | Two things happen in an order nobody planned. | happens only sometimes, random bug I cannot repeat, two users at the same time, works on second try
development.embedded.sensor-smoothing | Sensor smoothing | Filtering trades response speed for noise reduction. | iot esp32 jitter readings
development.frontend.interaction-performance | Interaction performance | Keep the main thread free so taps get a quick response. | website lag when clicking, inp, page freezes, react slow render
development.learning.browser-rendering | How a browser draws a page | HTML and CSS become trees, then sizes, then pixels, then layers. | what happens when a page loads, how does the browser show things, reflow and repaint
development.learning.learn-by-rebuilding | Learning by rebuilding something small | Rebuild a tiny version of a thing you use, then compare. | learn programming by doing, stop watching tutorials, understand how it works inside
development.observability.structured-logging | Structured logging | Write logs as fields so they can be searched and counted. | better logs, debug production, log json, trace request
development.performance.list-virtualization | List virtualization | Only visible rows and a buffer need active views. | my app is slow when opening long lists, long list lag, flatlist slow, infinite feed slow
development.planning.buy-or-build | Buy, adapt or build | Compare the full cost over three years, not the first month. | build my own or use existing, should I use a ready made service, custom software or not
development.practice.codebase-orientation | Codebase orientation | Learn an unfamiliar project from its entry points, data and tests before changing it. | understand codebase, help me improve my existing codebase, new to this project, explain this project
development.practice.emerging-language-support | Emerging language support | New or private languages need a versioned specification and examples. | new languages compiler syntax mend blood experimental
development.practice.skill-discovery | Skill discovery | Match a missing capability to a reusable instruction package. | find skills repo tools agent install
development.practice.small-reversible-changes | Small reversible changes | Change one thing at a time and keep a way back. | safe refactoring, ai changed too many files, big pull request
development.practice.technique-benchmark | Technique benchmark | Compare a new technique against the existing baseline on a representative workload. | faster modern optimization new techniques performance proof
development.practice.version-aware-coding | Version-aware coding | A supported solution depends on the resolved toolchain and target. | my ai keeps using old code, ai writes outdated code, my ai keeps writing outdated flutter code, deprecated api
development.quality.first-session-checklist | First session checklist | Lead users to a useful result and a reason to return. | users do not come back, onboarding flow, users quit after signup, getting started onboarding come back tomorrow
development.quality.launch-rehearsal | Launch rehearsal | Practice failure recovery before rollout. | help me prepare my app for launch, is my app ready to launch, production ready, prepare my app for launch
development.quality.review-mining | Review mining | Turn low ratings into product decisions. | analyze competitor reviews, what do users complain about, competitor app store complaints reviews screenshot
development.quality.runtime-profiling | Runtime profiling | Find the highest measured cost in one user flow. | app is slow, find performance bottleneck, make my app faster, 10x performance
development.quality.test-suite-triage | Test suite triage | Separate unstable tests from expensive ones. | tests are slow, tests fail randomly, flaky tests, flaky tests slow purge
development.reliability.idempotency | Idempotency | Repeated deliveries produce one intended effect. | duplicate webhook retry repeated job
development.reliability.incident-response | Handling an outage | Stop the damage first, find the cause second and learn without blame. | site is down what do I do, production is broken, after an outage
development.reliability.private-pages-in-shared-cache | Private pages in a shared cache | A cache between server and visitor must never keep a page that belongs to one person. | users see other people's account, logged in as someone else, wrong user's data after adding a cdn
development.reliability.retry-with-backoff | Retry with backoff | Repeat failed calls after growing, slightly random waits, and then stop. | api call fails sometimes, rate limit 429, network errors, exponential backoff
development.reliability.safe-database-change | Changing a database without downtime | Add the new form, copy, switch, and only then remove the old one. | change database while live, rename a column safely, database migration without downtime
education.assessment.assessment-with-ai-around | Grading when AI can write the essay | Grade thinking you can see: steps, choices and a short talk. | students use chatgpt for essays, ai detectors are wrong, cheating with ai, change my exam
education.assessment.clear-rubric | A rubric with few rows | Three to five things you look for, each with an example of good. | grade essays fairly, grading takes too long, students complain about grades
education.learning.retrieval-practice | Retrieval practice | Learners recall before seeing a solution. | study revision exam recall
education.learning.study-plan | A study plan that holds | Work back from the date, test yourself and leave free days. | study for an exam, learn a new career, where do I start learning, self study plan
education.planning.backward-design | Plan from the end | Decide what learners can do at the end and how you will see it, then plan lessons. | plan a course, lesson plan, create a training
education.planning.hands-on-before-symbols | Objects, pictures, then symbols | Learners handle a thing, draw it and only then write the formula. | teach fractions, kids do not understand math, explain math with objects
education.planning.one-task-many-levels | One task for all levels | Everyone starts the same activity, and it can go very deep. | class with different levels, mixed ability activity, some students finish early, differentiate without different worksheets
education.teaching.explain-with-analogy | Explaining something hard in simple words | One picture from daily life, and where it stops being true. | explain like I am five, explain to a beginner, explain a technical thing to my family
education.teaching.misconception-check | Finding the wrong idea | A short question whose wrong answers show how someone thinks. | students nod but do not understand, check understanding in class, common mistakes
education.teaching.worked-examples | Worked examples that fade | Show a full solution, then leave out more and more steps. | students cannot start problems, explain step by step, learn a new skill faster
education.tools.offline-learning-server | A learning library without internet | One small computer keeps the content and shares it over local WiFi. | school without internet, offline encyclopedia for kids, offline lessons and videos
gaming.accessibility.game-accessibility-options | Game accessibility options | Offer remapping, readable text, motion controls and assists from the start. | colorblind mode, make game accessible, subtitles in game, remap controls
gaming.ai.behavior-tree | Behavior tree | Organize enemy decisions as a tree of conditions and actions. | enemy ai, npc behavior, enemies are dumb, state machine is a mess
gaming.balance.difficulty-curve | Difficulty curve | Raise one demand at a time and give rest after peaks. | players quit at a level, game too hard, game too easy after a while
gaming.balance.dominant-strategy | Breaking a dominant strategy | When one choice always wins, make others attractive before you weaken it. | everyone uses the same weapon, one build is too strong, players ignore most cards, nerf made players quit
gaming.balance.telemetry-questions | Reading play data | Start with a question, then compare choices with results for the same kind of player. | what do my game logs say, analyze playtest data, thousands of game runs
gaming.design.core-loop | Core loop | Describe the short cycle of action, reward and choice that players repeat. | game is boring, what should my game be, game idea, players get bored
gaming.design.first-ten-minutes | Teaching without a tutorial wall | Let players learn by doing one safe thing at a time. | players do not understand my game, tutorial is boring, nobody reads the instructions
gaming.design.game-economy | Game economy | Track where money or resources come from and where they go. | players have too much gold, game currency balance, prices in my game
gaming.design.playtesting | Playtesting | Watch people play in silence and record what they do. | test my game with players, get feedback on game, players do not understand
gaming.design.vertical-slice | Vertical slice | Finish one small part of the game to final quality before making the rest. | how to plan my game, game production, prototype vs final
gaming.game-feel.animation-blending | Animation blending | Mix two or more clips over a short time so changes between them do not pop. | animation snaps, animation pops, jerky animation transition, walk to run transition
gaming.game-feel.animation-cancellation | Animation cancellation | Let chosen actions interrupt the end of an animation. | stuck in animation, cannot dodge while attacking, combat feels slow and locked, animation cancel
gaming.game-feel.anticipation | Anticipation | A readable pose predicts the swing. | attack comes out of nowhere, cannot see attack coming, wind up before attack, windup telegraph
gaming.game-feel.camera-framing | Camera framing | Place the camera so the player sees what matters next, not only the character. | camera shows wrong thing, cannot see enemies, look ahead camera, camera feels bad
gaming.game-feel.camera-lag | Camera lag | Let the camera follow a moment behind the character so changes of direction are visible. | camera follow feels rigid, smooth camera follow, camera smoothing
gaming.game-feel.combat-game-feel | Combat game feel | Compare the same 10-damage strike with feedback layers switched on individually. | my game feels stiff, attack animation lacks impact, character attacks feel like they have no weight, make combat feel powerful
gaming.game-feel.controller-feedback | Controller feedback | Use short vibration patterns that match what happens on screen. | rumble, haptics, vibration, phone vibration in game
gaming.game-feel.coyote-time | Coyote time | A short grace period allows a jump after leaving a ledge. | jump does not register at edge, missed jump on ledge, game feels unfair, jump ledge missed late platformer
gaming.game-feel.dynamic-field-of-view | Dynamic field of view | Widen the view slightly at high speed and narrow it for focus. | sprint does not feel fast, sense of speed, fov kick, racing game feels slow
gaming.game-feel.environmental-feedback | Environmental feedback | Make the world react to the player with dust, bending grass, marks and moving props. | world feels dead, environment does not react, footprints, grass bending
gaming.game-feel.finishing-slow-motion | Finishing slow motion | A time stretch emphasizes the final strike. | slow motion kill, final blow effect, last hit finisher slo mo
gaming.game-feel.foot-planting | Foot planting | Feet stay anchored during the contact phase. | character feet are sliding, foot sliding, ice skating walk, moonwalking animation
gaming.game-feel.hit-stop | Hit stop | A brief pause emphasizes contact. | attacks feel weak, impact freeze, attack freeze, hitstop
gaming.game-feel.hud-damage-trail | HUD damage trail | A second fill trails the current health value. | damage numbers, damage indicators, health bar feedback, player does not notice damage
gaming.game-feel.impact-particles | Impact particles | A burst locates contact. | hit sparks, no visual effect on hit, sparks dust debris
gaming.game-feel.input-buffering | Input buffering | Remember a button press for a few frames and use it as soon as the action becomes possible. | controls feel unresponsive, button press ignored, inputs get dropped, combo does not come out
gaming.game-feel.inverse-kinematics | Inverse kinematics | Work out joint angles from where a hand or foot should end up. | IK, hand does not touch the object, feet float on stairs, feet go through floor
gaming.game-feel.knockback | Knockback | The target visibly recoils away from the blow. | enemy does not react to hit, push enemy back, recoil pushback
gaming.game-feel.layered-sound | Layered sound | Transient, body and tail give a hit texture. | hit sound is weak, sound effects feel flat, impact audio sfx
gaming.game-feel.momentum | Momentum | Give movement acceleration, deceleration and turn rules instead of instant speed. | movement feels robotic, character stops instantly, movement feels floaty, slippery controls
gaming.game-feel.motion-trail | Motion trail | A fading ribbon traces the weapon path. | sword trail, swing is hard to see, weapon arc slash smear
gaming.game-feel.motion-warping | Motion warping | Adjust the root movement of a clip so it ends exactly at a target. | attack misses because of distance, vault does not line up, character snaps to ledge
gaming.game-feel.recoil | Recoil | Push the weapon, arms and view back when a shot is fired, then recover. | gun feels weak, shooting feels bad, weapon kick
gaming.game-feel.screen-shake | Screen shake | A short camera impulse marks contact. | camera shake, explosion has no impact, camera kick
gaming.game-feel.secondary-motion | Secondary motion | Let hair, cloth, tails and gear follow the body with a small delay. | character looks stiff, hair does not move, cloth physics, follow through
gaming.game-feel.squash-and-stretch | Squash and stretch | A brief shape change conveys weight. | stiff character, objects feel rigid, jelly bounce, rubbery deformation
gaming.multiplayer.client-side-prediction | Client-side prediction | Move the local player at once and correct later when the server answers. | multiplayer input lag, online game feels delayed, rubber banding, player movement delay online
gaming.multiplayer.interest-management | Interest management | Send each player only the objects that matter to them. | too much network traffic, multiplayer bandwidth, many players lag, wallhack prevention
gaming.multiplayer.skill-based-matchmaking | Skill-based matchmaking | Group players of similar strength while keeping waiting time and delay acceptable. | matches are unfair, matchmaking system, ranked mode, elo
gaming.optimization.draw-call-batching | Draw call batching | Draw many similar objects with few instructions to the graphics card. | too many draw calls, many objects slow, gpu instancing, texture atlas
gaming.optimization.frame-budget | Frame budget | Give rendering, physics, scripts and everything else a fixed share of each frame. | game is laggy, low fps, fps drops, optimize mobile game
gaming.optimization.level-of-detail | Level of detail | Distant objects can use cheaper representations. | glb low fps gpu mesh heavy
gaming.optimization.object-pooling | Object pooling | Reuse bullets, particles and enemies instead of creating and destroying them. | game stutters when shooting, garbage collection spikes, spawning causes lag
gaming.physics.fast-object-collision | Fast objects passing through walls | A fast object can be before a thin wall in one step and behind it in the next. This is called tunneling. | falls through the floor, bullet goes through wall, player goes through ground when fast, collision only fails on slow computer
gaming.physics.fixed-timestep | Fixed physics timestep | Physics advances in equal steps, however fast the pictures are drawn. | game runs different on slow pc, jump height changes with fps, physics depends on frame rate
gaming.world.greyboxing | Greyboxing | Build a level from plain blocks to test size, flow and sight lines before art. | blockout, level feels empty, level layout, how to design a level
gaming.world.seeded-generation | Seeded generation | Generate worlds from a number so that the same number always gives the same world. | procedural world, random level generator, infinite terrain, minecraft world generation
marketing.analytics.ad-incrementality | Did the ads cause the sales? | Compare with what would have happened without the ads. | agency says ads work but revenue is flat, is my ad spend worth it, roas looks too good, check my marketing agency
marketing.analytics.cohort-retention | Cohort retention | Compare groups at equal time since joining. | campus ambassador growth signup
marketing.content.content-pillars | Content pillars | Three or four lasting themes make a plan that one person can keep up. | what should I post, content calendar for small business, weeks of posts, social media plan
marketing.content.tone-of-voice | Tone of voice | Describe how you sound with pairs of do and do not. | sound less salesy, warm but professional, writing sounds corporate, apology email to customers
marketing.email.clicks-in-a-newsletter | From opened to clicked | One reader, one reason, one clear link. | newsletter opens but no clicks, low click rate, nobody clicks my email
marketing.email.win-back-readers | A list that stopped reading | Clean the list, say what changed and let people choose less. | nobody opens my newsletter, newsletter open rate dropped, emails go to spam
marketing.launch.honest-testimonials | Asking for testimonials | Ask about the doubt before, the result and the surprise. | get customer reviews, testimonials for my website, case study
marketing.launch.positioning-statement | Positioning statement | Say who the product is for, what it replaces and why it is better, in one sentence. | landing page headline, explain my product, product messaging
marketing.launch.small-campaign-test | Testing a campaign with little money | Write what result would stop it before you spend. | first ads with small budget, test my marketing idea, which channel works
marketing.search.local-listing | Being found nearby | A complete map entry with real pictures and answers brings more than a new website. | show up on google maps, local customers cannot find me, small shop online
marketing.search.search-intent | Writing for what people search | Look at what the results answer, and answer it better. | seo for my site, no visitors from google, blog gets no traffic
marketing.search.visible-in-ai-answers | Being named by AI assistants | Assistants repeat what clear, trusted pages say about you. | chatgpt does not mention my shop, show up in ai search, ai recommends my competitor
productivity.automation.automate-with-what-you-have | Automating office work without installing anything | Use the functions that are already in your office programs. | automate excel report, copy paste every week, locked work laptop, same report every monday
productivity.automation.automation-worth-it | Is it worth automating? | Compare the time saved with building, upkeep and the harm of a silent mistake. | should I automate this, save time on repetitive work
productivity.communication.delegate-with-outcome | Handing over work | Give the result, the limits and the check-in time, not the steps. | how to delegate, team asks me everything, I do everything myself
productivity.communication.email-triage | Getting an inbox under control | Decide once for each message: answer, plan, hand over or delete. | too many emails, inbox out of control
productivity.meetings.async-update | Written updates instead of status meetings | A short text on a fixed day answers the questions before they are asked. | status meeting alternative, remote team in different time zones, daily standup is a waste
productivity.meetings.meeting-audit | Cutting meetings for good | Remove the reason for a meeting, not only the meeting. | too many meetings, meetings all day, cancelled meeting came back, reduce meetings
productivity.notes.decision-log | Decision log | A decision log distinguishes commitments from discussion. | meeting notes tasks owner
productivity.notes.filing-by-use | Filing by next use | Put things where you will look for them, with a date first in the name. | organize my files, cannot find documents, folder structure
productivity.notes.leave-a-notes-app | Moving notes out of an app | Export to plain files, move in small steps and check links and attachments. | export evernote, move my notes to markdown, leave notion, keep my notes for decades
productivity.planning.forgiving-task-system | A task system that survives neglect | One list, few rules and an easy way back after weeks away. | I always abandon my planner, adhd to do list, todo app does not stick, organize my life without guilt
productivity.planning.prioritize-by-cost-of-delay | What to do first | Ask what gets worse if it waits, and how long it takes. | everything is urgent, how to prioritize, too many projects
productivity.planning.weekly-review | Weekly review | Twenty minutes to empty the inboxes, look ahead and choose. | plan my week, always busy but nothing done, too many things to do
security.practice.account-takeover-first-hour | First hour after an account was taken over | Cut off access, save evidence and warn others, in that order. | my account got hacked, someone logged into my email, hacked instagram
security.practice.backup-and-restore | Backup and restore | Prove that data can be restored before you need it. | lost database, disaster recovery, backup database
security.practice.binary-exploitation-path | First steps in binary exploitation | Learn memory and the debugger before the tricks. | pwn challenges, buffer overflow beginner, binary with a port number
security.practice.dependency-hygiene | Dependency hygiene | Use few dependencies, pin them, and watch them for known problems. | vulnerable packages, npm audit, supply chain, outdated dependencies
security.practice.email-sender-protection | Stop others from sending mail in your name | SPF, DKIM and DMARC let receivers reject false mail from your domain. | someone sends emails as our company, our mail goes to spam, spoofed email
security.practice.least-privilege | Least privilege | Give each person, service and tool only the access it needs. | too many permissions, limit access, iam roles, agent has access to everything
security.practice.object-level-authorization | Object-level authorization | Check on the server that this user may access this exact record. | users can see other users data, idor, row level security, supabase rls
security.practice.password-and-session-handling | Password and session handling | Use a maintained library and safe settings instead of writing sign-in yourself. | login system, store passwords, jwt or session, authentication implementation
security.practice.personal-security-basics | Security basics for a small group | A password manager, a second factor, updates and backups stop most common trouble. | security for a small office, protect my family online, where do I start with security
security.practice.safe-hacking-practice | Learning security legally | Practise only on systems made for it or with written permission. | learn ethical hacking, beginner ctf, how do I start with hacking challenges, binary and port ctf
security.practice.secret-management | Secret management | Keep keys out of code, logs and prompts, and make them easy to replace. | api key in github, leaked key, store passwords in code, env file
security.practice.threat-model | Threat model in an hour | Ask what you protect, from whom, how they would get in and what you do about it. | what could go wrong with security, is my app safe, how would someone attack this
security.review.pre-release-review | Pre-release review | A defensive review checks configuration and existing safeguards. | safe project vulnerabilities secrets supabase rls deploy
