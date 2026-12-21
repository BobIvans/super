# Krypton — голосовой Creator & Growth Startup, RU/EN Music Lab, Web3 Security и безопасная Commerce

> Репозиторий: BobIvans/super  
> Связанная архитектура: PR #1 — provisional SUPER architecture baseline  
> Дата снимка: 21 декабря 2026 года  
> Статус: PROPOSED / BRAINSTORMING + IMPLEMENTATION GUIDE. Документ не подключает аккаунты, не запускает GPU, не публикует контент, не тратит рекламный бюджет и не проводит финансовые операции.

## 0. Новая продуктовая тема

### Рабочее название

**PRIVET Studio / Krypton Creator OS** — предварительное название для Russian-first AI Creator & Growth Studio. Название не проверено как бренд или торговая марка; до публичного запуска нужна проверка товарных знаков, домена и аккаунтов.

### Проблема

Сегодня у независимого музыканта, стримера или малого бренда контент разбросан по разным инструментам:
- голосовые идеи и заметки;
- тексты, рифмы и перевод;
- DAW, запись, сведение, Auto-Tune;
- AI-видео и монтаж;
- TikTok, YouTube, Instagram и Twitch;
- реклама, аналитика и работа с авторами;
- магазин, поставщики, платежи и возвраты;
- проекты, права, лицензии и исходники.

Мы создаём не просто генератор контента, а voice-first операционную систему, которая превращает намерение в проверяемую цепочку действий.

### Основной цикл продукта

**VOICE / TEXT IDEA → PLAN → ORIGINAL RU LYRICS → EN ADAPTATION → MUSIC / AUDIO → VIDEO → CAPTIONS → PLATFORM DRAFTS → APPROVAL → PUBLISH → ANALYTICS → NEXT ITERATION**

Каждый шаг сохраняет исходник, модель, параметры, права, стоимость, версию и результат. Следующая итерация использует фактическую аналитику, а не только субъективную оценку.

### Первое творческое направление: «ПРИВЕТ»

Пользователь прислал YouTube Topic-ссылку на «ПРИВЕТ» — АКУЛИЧ × Молодой Платон, Release - Topic. Это используется как ориентир по задаче и аудитории, а не как разрешение использовать запись, авторские голоса, текст, обложку или визуальные материалы.

- Не выдавать Release - Topic за собственный канал или аккаунт пользователя.
- Создать отдельный пользовательский бренд и собственный контролируемый канал.
- Не копировать конкретную мелодию, текст, вокал, likeness или характерные визуальные решения артистов.
- Использовать широкие жанровые ориентиры: современный русскоязычный pop-rap, короткий hook, мелодичный припев, playful energy, контраст RU/EN и оригинальная музыкальная тема.
- Трек «ПРИВЕТ» можно использовать в публикации или рекламе только при наличии соответствующего разрешения/лицензии либо через разрешённую конкретной платформой музыкальную библиотеку для подходящего типа контента и рынка.

## 1. Что отличает продукт от существующей конкуренции

TikTok уже имеет Symphony / Symphony Creative Studio / Symphony Agent: AI-видео, сценарии, аватары, перевод и дубляж, анализ рекламных трендов и варианты креативов. Это означает, что одно только «создавать TikTok ads с помощью AI» — слабая точка дифференциации.

Runway уже предлагает shot-by-shot AI music-video generation, редактирование видео, сохранение последовательности персонажа между кадрами и производство музыкальных визуалов. Поэтому не нужно строить собственный video diffusion engine до доказательства, что адаптеры и pipeline не решают задачу.

### Наша потенциальная дифференциация

1. **Voice-first end-to-end:** от русской голосовой идеи до готового RU/EN пакета клипов, песен, постов и кампаний.
2. **Cross-platform by design:** единый проект и медиабиблиотека для TikTok, YouTube, Instagram, Twitch и музыкальных дистрибьюторов, но с отдельными правами и API-capabilities каждой платформы.
3. **Russian-first localization:** не буквальный перевод, а отдельная английская адаптация смысла, размера строк, ударений, рифм, ритма, сленга и CTA.
4. **Real audio path:** локальный DAW, Auto-Tune и OBS для низкой задержки — не cloud LLM в мониторинговом аудиоконтуре.
5. **Evidence and rights graph:** каждая композиция, запись, визуал, рекламный claim и коммерческий актив имеет происхождение, права и версии.
6. **Unified private workspace:** контекст проектов, репозитории, медиаматериалы и voice commands связываются через приватный Vault и один control plane.
7. **Web3 as security evidence, not hype:** read-only monitoring, proof hashes, supplier/fulfilment receipts и usage accounting; не собственный custodian или обещание «блокчейн исключает кражи».
8. **Commerce bridge:** обычные товары, в первую очередь одежда и аксессуары, с проверкой поставщиков, остатков, маркировки, платежей, доставки и возвратов.

## 2. Система и ownership трёх репозиториев

### Miniature Inference — единственный control plane

Repository: https://github.com/BobIvans/miniature-infrence

Его ответственность:
- voice intent → GoalContract;
- единый Goal/Task DAG;
- единственный event/decision ledger;
- авторитетная worker registry;
- permissions, data classification, budget и model/tool routing;
- idempotency, leases/fencing, cancellation и STOP;
- независимый evaluator;
- единственный integration writer;
- межрепозиторные TaskReceipts и aggregate PR.

Miniature создаёт задачи и назначает workers. Он не должен копировать реализацию RepoIntel или SUPER inference engine.

### SUPER — inference и swarm execution specialist

Repository: https://github.com/BobIvans/super

Его ответственность:
- DeepSeek-V4.1-Flash-1214 на 4 × MI300X, TP4;
- vLLM + ROCm + AITER baseline;
- immutable runtime manifests;
- Experiment Registry, exclusive GPU lease и Benchmark Runner;
- research/build/quality agent lanes;
- isolated workers для заранее делегированных задач;
- измерение aggregate verified goodput;
- анализ результатов, evidence и handoff обратно в Miniature.

SUPER не назначает глобальные Krypton-задачи, не имеет собственной второй базы памяти и не распоряжается другими репозиториями без делегированного task contract.

### Studious Pancake — RepoIntel и Web3/domain specialist

Repository: https://github.com/BobIvans/studious-pancake

Его ответственность:
- канонический deterministic RepoIntel graph и retrieval;
- SHA-bound context/evidence capsules;
- source/data/provider contracts;
- Solana/Web3 market intelligence;
- read-only chain and transaction observation;
- simulation и sender-free paper/shadow;
- собственные доменные тесты и data receipts.

Miniature и SUPER получают данные и task results через версионированный adapter. Не создавать второй RepoIntel или второй DeFi engine.

### Один управляющий контур

VOICE → LOCAL ASR → MINIATURE GOAL/TASK AUTHORITY → ROUTE TO SUPER / STUDIOUS PANCAKE / PC COMPANION → TASK RECEIPTS → INDEPENDENT EVALUATOR → ONE INTEGRATION WRITER → HUMAN APPROVAL.

SUPER может параллельно готовить много CPU/research/test задач, но TP4 GPU experiments используют один lease на все четыре карты и выполняются последовательно. Много agent requests могут идти через один endpoint как одна измеряемая swarm-нагрузка. Не запускать независимые benchmark-процессы на тех же GPU.

## 3. Voice OS и PC control

### 3.1 Командный pipeline

1. Push-to-talk или явное голосовое начало.
2. Локальная ASR-транскрипция, если она подходит по качеству и языку.
3. Intent extraction: проект, задача, актив, команда, язык, срок, ожидаемый результат.
4. Отображение нормализованной команды в UI.
5. Policy check: можно ли выполнять автоматически или нужен approval.
6. Создание Goal/Task в Miniature.
7. Назначение scoped worker.
8. TaskReceipt с результатом, источниками, diff и стоимостью.
9. Голосовой и визуальный отчёт.

### 3.2 Голосовые команды

Примеры безопасных команд:

- «Запусти новую тему ПРИВЕТ, создай 5 оригинальных русских hook-вариантов».
- «Переведи эти четыре строки на английский, сохрани размер и рифму».
- «Сделай две версии TikTok-клипа, но оставь их в drafts».
- «Открой папку Creator Project и покажи текущий Git diff».
- «Проверь статусы PR в трёх репозиториях».
- «Подготовь музыкальный релизный пакет и список отсутствующих прав».
- «Проверь моего поставщика одежды по реестрам и подготовь risk report».
- «Посмотри разрешения моего публичного wallet address в read-only режиме».
- «Останови dispatch и покажи активные worker/GPU leases».

### 3.3 Защита от голосового spoofing

Голосовое распознавание не доказывает личность и не является достаточным подтверждением платежа или иной consequential операции.

- Push-to-talk по умолчанию.
- Отдельный visible microphone/recording indicator и STOP.
- Short-lived session token, nonce, timestamp и replay protection.
- Синтезированный/проигрываемый голос не получает автоматических административных прав.
- Текст из видео, стрима, комментариев, субтитров, файлов и веб-страниц считается недоверенными данными.
- LLM выдаёт typed intent, а не произвольную shell-команду.
- Локальный PC executor сопоставляет intent только с allowlisted actions.
- Любые действия с деньгами, секретами, публичными публикациями или удалением требуют дополнительного подтверждения в доверенном UI.

### 3.4 Windows PC companion

Предлагаемая архитектура:
- пользовательский tray application;
- локальный IPC через Windows Named Pipes с ACL текущего пользователя;
- отдельный unprivileged worker;
- command registry с allowlist;
- журнал действий и TaskReceipt;
- OS credential store/DPAPI для локальных секретов;
- локальные OBS/DAW adapters через официально документированные interfaces;
- никаких общедоступных портов управления.

Разрешённые действия: открыть выбранное приложение/проект, показать Git status/diff, выполнить зарегистрированный тест, создать локальную папку проекта, открыть OBS/DAW, создать черновик публикации. Неизвестная команда блокируется.

Запреты по умолчанию: cookie/session extraction, password stores, keylogging, скрытая запись, скрытая съёмка экрана, извлечение API keys, чтение wallet secrets, unrestricted PowerShell, удаление данных и публикация без подтверждения.

## 4. RU → EN rhyme/localization engine

### 4.1 Это не буквальный перевод

Для каждой пары языков хранить:
- source_language / target_language;
- исходную мысль и intended meaning;
- syllable count / stress map по строкам;
- approximate bar length / BPM / beat grid;
- rhyme family, internal rhyme, end rhyme;
- slang/register и аудиторию;
- words to preserve / words to avoid;
- clean/explicit classification;
- pronunciation guidance;
- human review и авторское утверждение финального текста.

### 4.2 Генерация вариантов

Для одного brief создать:
- A — natural Russian conversational;
- B — melodic pop-rap hook;
- C — faster rhythmic rap;
- D — English adaptation, preserving meaning and flow, not literal words;
- E — bilingual call-and-response.

Оценки — вспомогательные, не абсолютные:
- semantic preservation;
- syllable/stress fit;
- rhyme density;
- pronunciation ease;
- originality / similarity warning;
- hook memorability (human review);
- rights/provenance.

Не генерировать lyrics как близкую замену существующему защищённому тексту. Не вставлять полные тексты известных песен. Не копировать голос или конкретную личность артиста. Использовать оригинальные beats, licensed samples или явно разрешённые music libraries.

### 4.3 Демонстрационный оригинальный hook

Рабочий оригинальный вариант — не из присланного трека:

**RU**
> Включай этот город — у нас новый свет,  
> Из тихой идеи родился куплет.  
> Мы ловим момент, превращаем в сюжет,  
> Один голос — и миру звучит «привет».

**EN adaptation**
> Turn on the city, we're chasing the light,  
> A spark in the silence is taking its flight.  
> We shape every moment, give dreams a new set,  
> One voice, one world — and the sound says “hello”.

Это демонстрация независимого текста; перед коммерческим использованием всё равно нужен human review и проверка оригинальности.

### 4.4 Музыкальная production линия

IDEA → RHYME DRAFT → DEMO BEAT → VOCAL RECORDING → LOCAL AUTOTUNE → EDIT → MIX → MASTER → RIGHTS CLEARANCE → RELEASE PACKAGE → DISTRIBUTOR → ANALYTICS.

Оригиналы immutable. Dry vocal, processed vocal, instrumental, stems, project file, plugin chain, settings, model/tool version, samples and consent должны иметь отдельные provenance records.

## 5. Music/video/film/streaming и ads

### 5.1 Creator Studio pipeline

- Music project: songwriting, rhyme variants, beat and arrangement, recording, mixing, mastering.
- Video project: concept, storyboard, shot list, character continuity, generation, montage, subtitles, final export.
- Live project: OBS scenes, local monitoring, recording, event markers, chat/translation overlays.
- Distribution package: cover, title, caption, tags, subtitles, credits, links, claims review.
- Campaign package: brief, platform variants, rights, claims, audience eligibility, budget, approvals, delivery and analytics.

### 5.2 TikTok ads

Для коммерческих TikTok-видео:
- приоритет — TikTok Commercial Music Library или отдельная документированная лицензия, покрывающая конкретное использование;
- общая TikTok music library не считается автоматически разрешённой для рекламы бизнеса;
- CML-лицензия не переносится автоматически на YouTube/Instagram/Twitch или другие платформы;
- для каждой публикации хранить track ID, region, placement, date, license source и usage class;
- AI-generated media disclosure применять там, где это требуется правилами платформы;
- рекламный бюджет по умолчанию равен нулю; кампании сначала только drafts.

TikTok Symphony уже создаёт видео, скрипты, переводы, озвучку и трендовые варианты. Наш продукт использует платформенные инструменты там, где они подходят, и конкурирует интеграцией полного creator workflow, а не обязательной собственной заменой генеративных моделей.

### 5.3 YouTube / Instagram / Twitch / Spotify

- YouTube: для коммерческих роликов нужны соответствующие права на все аудио и визуальные элементы; Shorts Audio Library use нужно делать через разрешённые creation tools. Обычная загрузка трека в файл может вызвать стандартный Content ID claim.
- Instagram/Meta: проверять отдельно Sound Collection и соответствующие commercial rights; нельзя переносить лицензию TikTok на Meta.
- Twitch: OBS/encoder ведёт поток; Twitch EventSub/chat events подключаются отдельным OAuth adapter.
- Spotify: только разрешённые API use cases, metadata/link-out и отдельная distributor delivery. Spotify playback не использовать как источник звука для broadcast, video, ads, remix, sync или AI training; не создавать voice-agent playback control.

### 5.4 Компетиторная аналитика

Разрешено:
- анализировать публичные рекламные креативы и разрешённые платформенные insights;
- изучать hooks, duration, cut frequency, CTA, language, format and broad creative patterns;
- сравнивать собственные метрики и A/B creative variants;
- сохранять ссылки, dates, source and observation confidence.

Запрещено:
- обходить login/access controls;
- вытаскивать private analytics или cookies;
- копировать чужое видео/голос/музыку;
- создавать фальшивые отзывы, views, comments, followers, engagement;
- скрывать AI disclosure там, где оно требуется;
- использовать чувствительные персональные данные для рекламы.

## 6. Drug / medicines / pharmacy advertising boundary

Это отдельная policy boundary, а не обычная категория dropshipping.

### Блокируется

- illegal/recreational/controlled drugs;
- controlled substances and drug paraphernalia;
- prescription drug sales or promotion through ordinary dropshipping;
- unlicensed online pharmacy/dispensary;
- deceptive medical claims or unapproved weight-loss/performance/enhancement products;
- обход platform moderation, geographic restrictions или pharmacy licensing.

Мы не строим торговую, рекламную или логистическую воронку для контролируемых/незаконных наркотиков или неправомерного сбыта рецептурных препаратов.

### Возможная отдельная OTC pharmacy integration

В Латвии дистанционная продажа лекарств ограничена безрецептурными препаратами и аптекой, имеющей специальную лицензию/отметку для интернет-торговли. TikTok указывает для Latvia, что OTC medicines могут быть допустимы только при регистрации у соответствующего регулятора и таргетировании аудитории 18+; prescription medicines для Latvia не допускаются. Платформенное разрешение не заменяет аптечную лицензию и национальные правила.

Поэтому OTC может рассматриваться только как интеграция с проверенной лицензированной аптекой, после проверки точного SKU, регистрации, рекламы, возраста, fulfilment и юридических обязательств. В этом репозитории по умолчанию такая категория DENY, пока отдельная legal/compliance release не завершена.

Допустимый безопасный альтернативный контент:
- общественное здоровье и профилактика вреда;
- нейтральная образовательная информация;
- кампании отказа от курения/веществ, без рекламы препаратов и параферналий;
- контент, направляющий к лицензированным медицинским специалистам.

## 7. Clothes dropshipping и защита от краж/мошенничества

### 7.1 Сначала — простая товарная вертикаль

Первый commerce MVP — одежда и обычные аксессуары с проверяемым поставщиком, понятными размерами, качеством и возвратами.

Не смешивать:
- обычный fashion catalogue;
- косметику/электронику и товары с особыми требованиями;
- медицинские товары и лекарства;
- luxury-car lead generation;
- криптовалютные услуги.

Для каждого SKU:
- product/SKU/EAN/GTIN identity;
- manufacturer and supplier legal identity;
- material composition, sizing and care;
- origin/customs/tax information;
- photos and description version;
- safety/warnings/labels and responsible economic operator where applicable;
- stock timestamp and dispatch SLA;
- sample-inspection evidence;
- returns, warranty and recall policy;
- IP/trademark authenticity evidence.

### 7.2 Supplier verification

До первой масштабной закупки:
1. Проверить юрлицо, регистрационный номер, адрес, VAT ID и полномочия контактного лица.
2. Сверить получателя оплаты с юридической стороной договора.
3. Подтвердить изменение банковских реквизитов по независимому каналу.
4. Провести sample order на собственный адрес.
5. Проверить качество, материал, размерную сетку, маркировку, упаковку и срок отправки.
6. Провести test return/refund.
7. Зафиксировать SLA и ответственность за брак, lost parcel, returns, recalls и замену SKU.
8. Использовать лимиты и этапные платежи до формирования истории доверия.
9. Для брендовых товаров требовать доказательство подлинности и право перепродажи; counterfeit goods — deny.

### 7.3 Payment and buyer fraud protection

- Hosted checkout у надёжного PSP.
- PSP отвечает за card data, 3-D Secure и применимую Strong Customer Authentication; магазин не хранит card number/CVV.
- Idempotency keys для order/payment/webhook.
- Проверка signature/HMAC, timestamp, nonce и replay на provider webhooks.
- Manual review при конфликтующих risk signals, но не обвинение покупателя по одному IP/device signal.
- Сверка order amount, currency, shipping fee, tax и recipient.
- Risk rules versioned and auditable.
- Ограниченные refund roles, dual approval для крупных выплат и смены supplier payout account.

### 7.4 Защита физических посылок

Блокчейн не предотвращает физическую кражу посылки. Для реального theft prevention нужны:
- tamper-evident packaging;
- barcode/QR scan на pick/pack/dispatch;
- фото/packing receipt по минимальной privacy policy;
- insured shipping для дорогих товаров;
- carrier tracking и подпись при доставке;
- pickup one-time code / parcel locker для подходящих заказов;
- независимая проверка carrier webhook;
- dispute evidence package и сроки предъявления претензии;
- процедура расследования «поставщик → упаковка → carrier acceptance → transit → handoff → customer receipt».

Для заказа хранить append-only event chain с actor, timestamp, order ID, event ID, source, status, evidence hash и correction history.

### 7.5 EU consumer / product compliance

Для онлайн-продажи в ЕС учитывать:
- GPSR и обязательные сведения о производителе/ответственном экономическом операторе и идентификации/безопасности товара в online offer;
- права потребителя на дистанционную покупку, включая общее 14-дневное право отказа с исключениями;
- минимум 2-летнюю legal guarantee на товары в рамках применимых правил ЕС;
- локальные language, tax/VAT, returns, warranty, privacy и consumer-information requirements.

Dropshipping не снимает ответственность продавца перед покупателем. Договор с поставщиком не отменяет обязательства магазина по возврату, доставке, качеству и информации.

## 8. Web3 Security App

### 8.1 Что Web3 добавляет

Web3 security layer — не магическая защита от мошенничества. Его роль:
- read-only wallet and contract observation;
- transaction simulation/decoding before user approval;
- unknown spender/unlimited approval alerts;
- chain ID and token contract verification;
- event and payment receipt tracking;
- hashes for supplier, packing and delivery receipts;
- usage receipts for inference and media generation;
- append-only evidence trail.

### 8.2 Что никогда не хранить в агентном контексте

- seed phrase;
- private key;
- recovery codes;
- exchange password;
- browser wallet session;
- raw signing key;
- card credentials;
- private user identity documents unless absolutely necessary and lawfully handled.

Use hardware wallet for owner-controlled signing where appropriate, and independent signer confirmation. Separate low-value operational wallets from treasury. Set chain/token/contract/recipient allowlists. No blind signing or unlimited approvals. Mainnet financial actions are disabled in this MVP.

### 8.3 On-chain privacy

В публичную сеть не записывать:
- имена и фамилии клиентов;
- домашние адреса;
- телефоны и email;
- tracking numbers;
- order details/invoices;
- personal or health data.

Если требуется tamper-evident proof, публиковать только ограниченный hash commitment после оценки linkability/privacy. Даже hash может стать идентификатором в совокупности с другими данными. Полные доказательства остаются encrypted off-chain.

### 8.4 MiCA / CASP

Хранение криптоактивов клиентов, обмен, перевод, исполнение ордеров или иная регулируемая crypto-asset service не являются обычной функцией магазина. После завершения общего EU MiCA transition 1 июля 2026 года нельзя строить клиентский crypto service на предположении, что старый переходный режим всё ещё действует. Проверять точное юридическое лицо и услуги по актуальному ESMA register и требованиям Latvijas Banka.

MVP:
- read-only chain intelligence;
- собственный wallet не хранит клиентские активы;
- fiat checkout через проверенного PSP;
- crypto payment, если он вообще нужен, через должным образом авторизованного провайдера после legal review;
- никаких autonomous signing, exchange, custody, lending, collateral transfer или client fund pooling.

## 9. Agent team и конкретные роли

| Agent | Функция | Доступ по умолчанию |
|---|---|---|
| Voice Intake | Перевод речи в structured goal | Draft Goal only |
| Miniature Supervisor | Единственная глобальная очередь и dispatch | Delegation authority |
| SUPER Swarm Lead | Декомпозиция делегированных задач на research/build/quality lanes | Scoped SUPER tasks |
| Repo Archaeologist | История всех трёх репозиториев, PR, тесты, архивы | Read-only |
| RU Lyrics Agent | Оригинальные строки, hook и рифмы | Project source assets |
| EN Adaptation Agent | По смыслу и ритму адаптирует английскую версию | Approved text only |
| Music Producer Agent | Beat briefs, BPM/key suggestions, arrangement | Licensed/original audio assets |
| Vocal Engineer Agent | Auto-Tune preset candidates, A/B and latency reports | Local audio telemetry; recording only with opt-in |
| Video Director Agent | Storyboards, shot prompts, continuity and edits | Project media only |
| Localization Agent | Captions, subtitles, descriptions, translations | Approved content |
| Rights/Compliance Agent | Music/master/sync/voice/likeness/advertising checks | Read-only evidence |
| Social Growth Agent | Platform drafts, creative tests and analytics | Drafts and approved aggregates |
| Ads Risk Agent | Market/category eligibility, claims and spend caps | No publish/spend permissions |
| Supplier Integrity Agent | Company/SKU/sample/stock/shipping verification | Read-only vendor records |
| Order Risk Agent | Payment and fulfilment anomaly triage | No payment custody |
| Web3 Observer | Chain monitoring and transaction decoding | Read-only RPC |
| Security Reviewer | Secrets, access, signing and webhook threat checks | Read-only review |
| Independent Evaluator | Test quality and policy gates | Protected tests; no implementation rights |
| Integration Writer | Единственный aggregate PR writer | Admitted patches only |

Agents may collaborate on evidence. Shared mutable state remains fenced and single-writer.

## 10. MVP and commercialization roadmap

### MVP 0 — Voice-to-Content (не требует GPU lease)

- Push-to-talk/text intake.
- One CreatorProject with source-linked memory.
- 5 original RU hook variants.
- 2–3 EN adaptations.
- Beat brief, BPM/key hypothesis, short original lyrics.
- 2 short-video scripts/storyboards.
- Caption/hashtag/description drafts in RU and EN.
- Rights manifest and content hash.
- TikTok/YouTube/Instagram drafts or manual export.
- No ad spend and no automatic publish.

### MVP 1 — Local Creator Studio

- Local DAW and Auto-Tune control via documented local interface.
- Dry/wet multitrack recording.
- OBS scene profiles and local test stream.
- Session/latency/CPU/underrun telemetry.
- Voice assistant on a separate command bus; never inside real-time monitoring path.

### MVP 2 — Growth and Ads

- TikTok Creative/Commercial Music eligibility.
- Creative variants, claims and policy checker.
- Ads drafts, audiences and budget proposal.
- Owner approves each campaign and amount.
- Read permitted analytics and learn from own A/B tests.
- No fake engagement, bots, paid followers or prohibited targeting.

### MVP 3 — Safe Clothing Commerce

- Supplier/KYB and SKU verification.
- Sample order and returns test.
- Catalog/stock/order pipeline.
- Hosted PSP checkout, SCA and idempotent webhooks.
- Fulfilment proof, carrier insurance/signature and dispute workflow.
- Consumer-rights, returns and product safety compliance.

### MVP 4 — Web3 Security / Provenance

- Read-only address/contract watcher.
- Approval/transaction risk report.
- Hash-based supplier, content and delivery receipts.
- Inference-usage accounting.
- No custody, client exchange or agent signer.

### MVP 5 — Cross-repo agent automation

- Miniature creates the Goal/Task DAG.
- SUPER runs scoped research/build/quality workers and serves the approved model endpoint.
- Studious Pancake returns SHA-bound RepoIntel and Web3 research evidence.
- Every change goes through an isolated branch, tests, independent review and one aggregate PR.
- One hundred or one thousand logical sessions are tested in deterministic simulation before production admission.
- GPU and external API limits remain separately measured.

### Commercial model hypotheses (not validated)

- Creator subscription for projects, localization, collaboration and templates.
- Usage-based credits for video/audio/inference rendering.
- Team/label/agency workspace with roles and approval flows.
- Optional managed campaign service with separately contracted media budget.
- Commerce fee or SaaS plan for ordinary products after supplier/consumer workflows pass legal review.
- Enterprise/on-prem privacy edition for teams with sensitive unpublished media.

Validate willingness to pay through interviews and small paid pilots; don't set financial projections from token-throughput assumptions.

## 11. Product metrics and competitive moat

Avoid optimizing views alone.

Track:
- idea-to-first-draft time;
- voice-command success and correction rate;
- RU→EN semantic and prosodic quality;
- approved assets per creator-hour;
- cost per approved asset;
- time from draft to authorized publish;
- music/video rights-clearance completion;
- retention by project and creator cohort;
- saves/shares/watch completion/conversion only where platform analytics allow;
- ad spend, attributed results and refund/chargeback rates;
- supplier on-time dispatch, defect rate, loss rate and return rate;
- verified task goodput and accepted patches/hour from the agent system.

The defensible product advantage should be the unified project graph, trusted context, language adaptation, local audio integration, permissioned automation and cross-platform evidence — not merely access to one generation model.

## 12. Voice-to-action state machine

CREATED → TRANSCRIBED → INTENT_PARSED → POLICY_CHECKED → AWAITING_APPROVAL (if needed) → TASK_CREATED → ASSIGNED → RUNNING → REVIEW → COMPLETED.

Additional states:
BLOCKED, WAITING_RESOURCE, WAITING_PROVIDER, NEEDS_USER_INPUT, CANCELLED, FAILED, RECOVERY_REQUIRED.

Never jump from transcribed speech directly to a payment, wallet signature, public post, ad activation, system command or deletion.

## 13. Hard safety, privacy and operational rules

- No sales or advertising funnel for illegal/recreational/controlled drugs.
- No prescription-medicine dropshipping.
- OTC online pharmacy only through a properly licensed Latvian pharmacy partner after ZVA and platform checks.
- No fake luxury brands, counterfeit clothes, fake reviews, fake followers, fake plays or manipulated metrics.
- No unauthorized use of artists' recordings, lyrics, voice, likeness, samples or video.
- No scraping hidden social account data or browser cookies.
- No secrets in code, prompts, event payloads or embeddings.
- No public blockchain PII.
- No agent-controlled customer funds or private keys.
- No mainnet signing or live financial automation.
- No ad spend, paid media generation or publishing without action-specific user approval.
- STOP is out-of-band and blocks new dispatch regardless of model output.

## 14. Immediate work queue for the three-repository swarm

| Priority | Task | Canonical owner | First deliverable |
|---|---|---|---|
| P0 | VoiceCommand schema, policy decision and voice TaskReceipt | miniature-infrence | JSON schema + replay tests |
| P0 | Cross-repository worker adapter and task handoff | miniature-infrence | signed/scoped task envelope + fixture |
| P0 | SUPER swarm supervisor adapter respecting Miniature authority | super | contract + state-transition tests |
| P0 | Studious RepoIntel evidence capsule adapter | studious-pancake | read-only capsule contract + SHA tests |
| P1 | RU rhyme and EN adaptation evaluation corpus | super / creator adapter | original golden set, metre/rhyme rubrics |
| P1 | TikTok/YouTube/Instagram rights-aware draft pack | creator adapter | Draft-only connector contracts |
| P1 | Local PC companion allowlist and secure IPC spec | desktop adapter | threat model + local IPC tests |
| P1 | Clothing supplier and SKU evidence schema | commerce adapter | test supplier dossier + sample receipt |
| P1 | Payment/webhook and fulfilment idempotency | commerce adapter | mocked PSP/carrier replay tests |
| P1 | Read-only Web3 security report | studious-pancake | public-address/contract fixtures |
| P2 | Web3 on-chain receipt privacy design | miniature policy + web3 adapter | threat/linkability review |
| P2 | Ad campaign policy matrix per country/platform | policy module | machine-readable deny/allow/needs-review matrix |
| P2 | Creator analytics and economics | miniature / analytics adapter | cost-per-approved-asset dashboard |
| P3 | Controlled GPU integration only after ready manifests | super | registered experiment and exclusive lease |

## 15. Acceptance gates before a real pilot

### Voice and PC
- Replay audio cannot authenticate or approve critical actions.
- Unknown PC commands fail closed.
- Shell access is an allowlist, not free-form LLM output.
- Every action has actor, timestamp, scope, result and audit receipt.
- STOP halts dispatch.

### Cross-repo agents
- Miniature remains the only global task authority.
- Every child task inherits parent permissions and budget caps.
- Stale lease/fencing token cannot commit.
- Shared code has one writer.
- Independent evaluator differs from implementer.
- No worker can self-merge.

### Music and media
- No unlicensed source track, stem, voice or video in commercial assets.
- RU/EN output has a human-approved final text.
- Platform music library is scoped to the platform/territory/placement it covers.
- AI disclosure and likeness rights are recorded.
- Dry originals and full project settings remain recoverable.

### Ads and medicines
- The target product/category is legal for the market.
- Claims are substantiated and landing page matches the ad.
- Platform permission/certification is checked for current country.
- Medicines deny by default except a properly licensed OTC pharmacy path with approvals.
- Ad spend remains zero until a separate signed budget approval.

### Clothes commerce
- Supplier identity, sample, SKU and authenticity are checked.
- Payment provider handles card/SCA scope.
- Return, warranty, delivery and defect responsibilities are clear.
- Every warehouse/carrier event is idempotent and evidence-backed.
- Lost parcel and chargeback can be investigated end to end.

### Web3
- Read-only by default.
- No customer PII on chain.
- No agent signing/custody.
- CASP authorisation is independently verified for any regulated provider.
- Contract risk report never claims to guarantee safety.

## 16. Current external policy/technical sources

### TikTok / music / advertising
- TikTok Symphony overview, June 22 2026: https://ads.tiktok.com/business/en/blog/tiktok-symphony-ai-creative-suite
- TikTok Symphony Agent, June 22 2026: https://ads.tiktok.com/business/en/blog/symphony-agent
- TikTok Commercial Music Library, updated July 2026: https://ads.tiktok.com/resources/help/article/how-to-use-the-commercial-music-library
- TikTok Dangerous Products or Services policy: https://ads.tiktok.com/resources/help/article/tiktok-ads-policy-dangerous-products-or-services
- TikTok Healthcare and Pharmaceuticals market rules: https://ads.tiktok.com/resources/help/article/tiktok-ads-policy-healthcare-pharmaceuticals

### YouTube
- YouTube monetization and commercial rights: https://support.google.com/youtube/answer/2490020
- YouTube claimed music restrictions / Content ID: https://support.google.com/youtube/answer/6364458
- YouTube Shorts music rules: https://support.google.com/youtube/answer/13053317
- YouTube Official Artist Channel guidance: https://artists.youtube/resources/channel-optimization/

### Latvia / medicines
- Latvian State Agency of Medicines online pharmacies: https://www.zva.gov.lv/index.php/en/patients-and-public/medicines/purchase-medicines-pharmacy/online-pharmacies
- TikTok Healthcare and Pharmaceuticals policy: https://ads.tiktok.com/resources/help/article/tiktok-ads-policy-healthcare-pharmaceuticals

### EU product, consumer and Web3 rules
- General Product Safety Regulation (EU) 2023/988: https://eur-lex.europa.eu/eli/reg/2023/988/oj/eng
- GPSR online-sales obligations (Article 19): https://eur-lex.europa.eu/eli/reg/2023/988/oj/eng
- EU online withdrawal rights: https://europa.eu/youreurope/citizens/consumers/shopping/returns/index_en.htm
- EU consumer guarantees: https://europa.eu/youreurope/business/selling-in-eu/consumer-contracts-guarantees/consumer-guarantees/index_en.htm
- MiCA regulation: https://eur-lex.europa.eu/eli/reg/2023/1114/oj/eng
- ESMA statement ending EU MiCA transitional period, 17 April 2026: https://www.esma.europa.eu/sites/default/files/2026-04/ESMA75-113276571-1679_Statement_on_the_end_of_transitional_periods_under_MiCA.pdf

## 17. Final operating doctrine

One voice command can create a multi-repository task graph, but only one system owns that graph. SUPER supplies inference and swarm execution; Miniature controls goals, permissions and STOP; Studious Pancake supplies evidence and domain intelligence.

The product should turn one original idea into a chain of useful, rights-cleared, measurable work:

**SAY IT → UNDERSTAND IT → WRITE IT → LOCALIZE IT → RECORD IT → PRODUCE IT → VERIFY RIGHTS → PACKAGE IT → APPROVE IT → PUBLISH IT → MEASURE IT → IMPROVE IT.**

The first proof is a single RU/EN CreatorProject that creates original lines, an English adaptation, a rights-cleared short-video draft, a local recording profile, a platform-ready caption pack and a complete TaskReceipt. Build and verify that vertical before scaling the agent count or launching paid commerce.
