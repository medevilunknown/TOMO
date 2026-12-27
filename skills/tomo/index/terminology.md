# Terminology

term.activation | Activation | The moment a new user first gets real value. | users sign up but do nothing
term.affordance | Affordance | A visible hint about what can be done with something. | does not look clickable
term.alternative-text | Alternative text | A short description of an image for people who cannot see it. | alt text, describe image for blind
term.ambient-occlusion | Ambient occlusion | Soft darkening where surfaces meet. | contact shadow, object looks floating
term.animating-on-twos | Animating on twos | Holding each drawing for two frames. | spiderverse style, choppy animation style
term.b-roll | B-roll | Extra footage used to illustrate or cover cuts. | cutaway clips, filler footage
term.baked-lighting | Baked lighting | Light calculated ahead of time and stored in textures. | lightmap, cheap shadows
term.bento-grid | Bento grid | A layout of boxes in different sizes. | apple style boxes
term.blend-space | Blend space | A set of clips mixed by values such as speed and direction. | mix walk and run
term.blue-green-deployment | Blue-green deployment | Running two versions and switching traffic between them. | deploy without downtime
term.cache-invalidation | Cache invalidation | Deciding when stored results are no longer valid. | old data shown, cache not updating
term.call-to-action | Call to action | The one thing you ask people to do next. | cta, button text landing page
term.canary-release | Canary release | Giving a new version to a small group first. | release to few users first
term.chiaroscuro | Chiaroscuro | Strong contrast between light and dark used to shape the subject. | dramatic shadows, half face dark
term.churn | Churn | The share of customers who stop using or paying. | customers leaving
term.circuit-breaker | Circuit breaker | Stopping calls to a failing service for a while. | one service breaks everything
term.code-graph | Code graph | A map of functions, files and the calls between them that tools can search. | graph of my code
term.codemod | Codemod | A script that rewrites code across many files. | change code everywhere automatically
term.compaction | Compaction | Replacing the older part of a conversation with a summary. | conversation was compacted, summarize chat history
term.confidence-interval | Confidence interval | A range that shows how uncertain an estimate is. | is this result real, error bars
term.confounding-variable | Confounding variable | A hidden factor that affects both things being compared. | correlation not causation
term.connection-pool | Connection pool | A set of open database connections shared by requests. | too many connections database
term.context-engineering | Context engineering | Choosing what a model sees at each step: instructions, tools, files and history. | what should be in the prompt
term.context-rot | Context rot | Answers become less reliable as the input grows, even before the limit is reached. | ai forgets middle of long text, long context worse answers
term.context-window | Context window | The amount of text a model can consider at once. | ai forgets earlier messages
term.cross-site-request-forgery | Cross-site request forgery | An attack that makes a signed-in browser send an unwanted request. | csrf token
term.cross-site-scripting | Cross-site scripting | An attack in which a page runs script supplied by someone else. | xss, user input shows html
term.data-drift | Data drift | A change in real data that makes a model less accurate over time. | model got worse
term.database-migration | Database migration | A versioned change to the structure of a database. | change table safely
term.database-transaction | Database transaction | A group of changes that all happen or none do. | half saved data, acid
term.debounce | Debounce | Waiting for a pause before reacting to repeated input. | search fires every key, too many requests typing
term.delta-time | Delta time | The time since the last frame, used to keep speed independent of frame rate. | game speed changes with fps, dt
term.dependency-injection | Dependency injection | Passing in what a component needs instead of creating it inside. | hard to test class
term.design-token | Design token | A named design value, such as a colour or distance, shared by many products. | css variables colors
term.diegetic-sound | Diegetic sound | Sound that the characters could hear. | sound inside the story
term.distillation | Distillation | Training a small model to imitate a larger one. | make model smaller
term.dutch-angle | Dutch angle | A tilted camera that makes a scene feel unstable. | tilted camera
term.dynamic-difficulty | Dynamic difficulty | Adjusting challenge to how the player is doing. | game adapts to player
term.easing-in-animation | Easing in animation | Gradual change of speed at the start or end of a movement, also called slow in and slow out. | slow in slow out
term.embedding | Embedding | A list of numbers that represents meaning, so similar texts are close together. | text to vector
term.entity-component-system | Entity component system | A design that keeps data in small components and behaviour in systems that process them. | ecs
term.establishing-shot | Establishing shot | A wide shot that shows where a scene takes place. | show location first
term.feature-flag | Feature flag | A switch that turns a feature on or off without a new release. | hide unfinished feature
term.few-shot-prompting | Few-shot prompting | Showing the model a few examples of the wanted result. | give examples to ai
term.fine-tuning | Fine-tuning | Training an existing model further on your own examples. | train ai on my data
term.fixed-time-step | Fixed time step | Running simulation at a constant rate, separate from drawing. | physics jitter, fixed update
term.flow-state | Flow state | Full concentration that appears when challenge matches skill. | difficulty balance, game too hard
term.foley | Foley | Everyday sounds recorded to match the picture. | footstep sounds
term.game-design-document | Game design document | A living description of the game's goals, rules, content and limits. | gdd, game plan document
term.gaussian-splatting | Gaussian splatting | Showing a captured scene as many soft coloured blobs. | 3d scan from video
term.glassmorphism | Glassmorphism | Translucent blurred panels over a colourful background. | frosted glass ui, blurry transparent card
term.golden-hour | Golden hour | The time near sunrise and sunset with low, warm light. | sunset light, warm soft light
term.guardrail | Guardrail | A check that limits what a model may receive or do. | stop ai doing bad things
term.guidance-scale | Guidance scale | How strongly an image model follows the prompt. | cfg, image too saturated
term.hallucination | Hallucination | Confident output that is not supported by facts. | ai makes things up, ai lies
term.harness-engineering | Harness engineering | Improving what surrounds a model: instructions, tools, memory, limits and checks. | same model different results, what is an agent harness
term.hitbox | Hitbox | The invisible area of an attack that can hit something. | attack area
term.hurtbox | Hurtbox | The invisible area of a character that can be hit. | damage area
term.hydration | Hydration | Attaching scripts to HTML that the server already produced. | hydration mismatch error
term.infrastructure-as-code | Infrastructure as code | Describing servers and services in versioned files. | automate server setup
term.inpainting | Inpainting | Regenerating only a selected part of an image. | fix hand in ai image, change part of photo
term.invincibility-frames | Invincibility frames | A short time in which a character cannot be hurt, often after being hit or while dodging. | i-frames, iframes, cannot be hit while dodging
term.j-cut | J-cut | The sound of the next shot begins before its picture. | hear before see
term.juice | Juice | Extra feedback that makes simple actions satisfying. | juicy, satisfying game
term.kerning | Kerning | Adjusting the space between two letters. | letters spacing looks wrong
term.kv-cache | KV cache | Stored results that let a model continue text without reading it all again. | long context uses memory
term.l-cut | L-cut | The sound of a shot continues over the next picture. | audio continues over next clip
term.lag-compensation | Lag compensation | Checking a shot against where targets were when the player fired. | my shots do not hit online
term.lazy-loading | Lazy loading | Loading something only when it is needed. | load images later, slow first load
term.leading-lines | Leading lines | Lines in the picture that guide the eye to the subject. | lines point to subject
term.lockfile | Lockfile | A file that records the exact versions installed. | package-lock, works on my machine
term.lora | LoRA | A small add-on that teaches a model a style or subject. | train style, custom character model
term.loudness-normalization | Loudness normalization | Adjusting sound to a target average loudness. | video too quiet, lufs
term.match-cut | Match cut | A cut that links two shots by a similar shape, movement or sound. | shape transition, clever transition
term.memoization | Memoization | Storing a result so the same work is not repeated. | avoid recalculating, usememo
term.message-queue | Message queue | A buffer that holds work until a worker is ready. | background jobs, slow task in request
term.metroidvania | Metroidvania | A game of one connected map that opens as abilities are gained. | unlock areas with abilities
term.minimum-viable-product | Minimum viable product | The smallest version that can test the main assumption. | mvp, what to build first
term.mixture-of-experts | Mixture of experts | A model that uses only some of its parts for each token. | moe, a3b meaning
term.model-context-protocol | Model Context Protocol | An open standard for connecting assistants to tools and data. | mcp, connect ai to apps
term.model-routing | Model routing | Sending each task to the cheapest model that can do it well. | choose model automatically
term.motion-matching | Motion matching | Choosing the best frame from a large animation database at every moment. | natural movement database
term.n-1-query | N+1 query | Running one query for a list and another for every item in it. | too many database queries
term.negative-prompt | Negative prompt | A list of things an image model should avoid. Only some models support it. | remove unwanted things
term.negative-space | Negative space | Empty area left on purpose around the subject. | empty space in picture
term.normal-map | Normal map | A texture that fakes small surface detail with light. | bumpy texture without geometry
term.occlusion-culling | Occlusion culling | Skipping objects that are hidden behind others. | do not draw hidden objects
term.onion-skinning | Onion skinning | Seeing nearby frames faintly while drawing the current one. | see previous frame
term.optimistic-update | Optimistic update | Showing the expected result before the server confirms it. | like button instantly, app feels instant
term.outpainting | Outpainting | Extending an image beyond its edges. | expand image, make image wider
term.overdraw | Overdraw | Drawing the same pixel several times in one frame. | transparent particles slow
term.overfitting | Overfitting | A model that memorizes its training data and fails on new data. | works in training not in real life
term.passkey | Passkey | A sign-in method that uses a key kept on the device instead of a password. | login without password
term.photogrammetry | Photogrammetry | Building a 3D model from many photographs. | photos to 3d
term.physically-based-rendering | Physically based rendering | Shading that follows how light and materials behave. | pbr, realistic material game
term.product-market-fit | Product-market fit | Clear signs that a group of customers strongly wants the product. | do people want my product
term.production-design | Production design | The planned look of sets, props, costumes and colour. | set design, world look
term.progressive-onboarding | Progressive onboarding | Teaching features when they are first needed. | too long tutorial
term.prompt-caching | Prompt caching | Reusing the processed beginning of a prompt to save time and money. | same instructions every request cost
term.property-based-testing | Property-based testing | Testing rules against many generated inputs. | find edge cases automatically
term.race-condition | Race condition | A fault that depends on which of two things happens first. | bug happens sometimes, random bug
term.rate-limiting | Rate limiting | Allowing only a set number of requests in a period. | too many requests, stop api abuse
term.reasoning-effort | Reasoning effort | A setting for how much a model thinks and checks before it answers. | thinking level
term.reduced-motion | Reduced motion | A system setting that asks for less animation. | animation makes me sick, motion sickness
term.reranking | Reranking | Sorting search results again with a more careful model. | search results wrong order
term.retopology | Retopology | Rebuilding a dense model with fewer, cleaner polygons. | clean up 3d scan
term.rigging | Rigging | Adding bones and controls to a model so it can be animated. | add bones to 3d model
term.rim-light | Rim light | Light from behind that outlines the subject. | glowing outline, edge light
term.roguelike | Roguelike | A game built on repeated runs, random content and lasting loss. | permadeath random runs
term.rollback-netcode | Rollback netcode | Predicting the other player's input and rewinding when the guess was wrong. | fighting game online
term.room-tone | Room tone | The quiet sound of an empty place, recorded to smooth edits. | silence sounds wrong
term.root-motion | Root motion | Character movement that comes from the animation clip instead of from code. | animation moves character
term.safe-area | Safe area | The part of a screen not covered by notches or controls. | content behind notch
term.sampling-temperature | Sampling temperature | A setting that controls how varied the output is. | ai too random, same answer every time
term.seed | Seed | The number that starts a random process. The same seed and settings can repeat an image. | repeat same image, same result ai
term.semantic-cache | Semantic cache | Returning a stored answer when a new question has the same meaning. | reuse old answers
term.semantic-versioning | Semantic versioning | Version numbers that show whether a change breaks compatibility. | what does major version mean, semver
term.server-authority | Server authority | Letting only the server decide what really happened. | stop cheating, anti cheat basics
term.server-side-rendering | Server-side rendering | Producing HTML on the server for each request. | ssr, page blank before js
term.service-level-objective | Service level objective | A target for how reliable a service should be. | slo, how reliable should app be
term.skeleton-screen | Skeleton screen | Grey shapes that hold the place of content while it loads. | grey loading boxes
term.skeuomorphism | Skeuomorphism | Interfaces that imitate real materials and objects. | ui looks like real object
term.smear-frame | Smear frame | A stretched drawing that stands in for very fast movement. | blurred cartoon motion
term.smoke-test | Smoke test | A quick check that the main functions work at all. | quick test after deploy
term.snapshot-test | Snapshot test | Comparing output with a stored copy. | snapshot keeps failing
term.social-proof | Social proof | Evidence that other people use or trust something. | testimonials
term.software-bill-of-materials | Software bill of materials | A list of every component in a product. | sbom, what is inside my app
term.spaced-repetition | Spaced repetition | Reviewing something at growing intervals. | remember longer, flashcards
term.speculative-decoding | Speculative decoding | A small model guesses the next words and the large model checks them, which speeds up output. | draft model faster
term.sql-injection | SQL injection | An attack in which input changes a database query. | user input in sql, prepared statements
term.strangler-pattern | Strangler pattern | Replacing an old system piece by piece while it keeps running. | rewrite legacy system
term.stylized-rendering | Stylized rendering | Shading that favours a clear art style over realism. | toon shader, cel shading, stylized graphics, cartoon look
term.subagent | Subagent | A second agent that handles part of the work with its own context. | agent delegates work
term.subsurface-scattering | Subsurface scattering | Light entering skin, wax or leaves and coming out softly. | glowing ears, realistic skin light
term.technical-debt | Technical debt | Extra future work caused by quick choices today. | messy code, code hard to change
term.telegraph | Telegraph | A clear warning before an enemy attacks. | enemy warning signal
term.test-double | Test double | A stand-in for a real part during a test, such as a mock or a stub. | mock api
term.threat-modeling | Threat modeling | Asking what could go wrong before building. | what could attackers do
term.three-point-lighting | Three-point lighting | A main light, a softer fill and a light from behind. | basic light setup, key fill rim
term.tick-rate | Tick rate | How often a game server updates the world each second. | server updates per second
term.token | Token | A piece of text that a model reads or writes. Usage is counted in tokens. | what is a token
term.tool-calling | Tool calling | A model asking the program to run a defined function. | function calling, ai uses api
term.tree-shaking | Tree shaking | Leaving unused code out of the final bundle. | bundle too big
term.uv-unwrapping | UV unwrapping | Flattening a 3D surface so a picture can be placed on it. | texture stretched on model
term.vector-database | Vector database | A store that finds items by similarity of meaning. | search by meaning
term.vector-graphic | Vector graphic | An image made of shapes that stays sharp at any size. | logo blurry when bigger, svg
term.visual-hierarchy | Visual hierarchy | Using size, contrast and position to show what matters first. | nothing stands out
term.webhook | Webhook | A request that one service sends to another when something happens. | notify my server
term.whip-pan | Whip pan | A very fast pan that blurs the image and can hide a cut. | fast blur transition
