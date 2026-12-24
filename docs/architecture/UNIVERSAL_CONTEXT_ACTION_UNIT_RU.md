# Universal Context & Action Unit — единый вход для исследований и продолжения работы

**ID:** U001  
**Статус:** локальный MVP реализован; интеграция с Krypton/Miniature и генеративными media-моделями ещё не завершена.  
**Владелец исполнения:** SUPER worker adapters.  
**Единственный координатор:** Miniature Inference.

## 1. Зачем нужен единый модуль

Пользователь не должен думать, в каком приложении возникла мысль и какой агент умеет её продолжить. Любой явно выбранный фрагмент становится **ContextCard**. Пользователь добавляет собственную мысль/инструкцию, выбирает действие и агента; модуль формирует **TaskProposal** с точной ссылкой на источник, требуемым исполнителем, стадиями работы и ограничениями. Miniature принимает решение о запуске и бюджете; SUPER исполняет только делегированную часть.

Один и тот же объект контекста можно повторно открыть, аннотировать, исследовать, превратить в задачу, передать другому агенту или продолжить после остановки. Не нужно копировать всю историю диалога в каждую сессию: передаются карточка, hash, выбранный фрагмент и необходимые артефакты.

## 2. Входы: пользователь выбирает источник, компьютер ничего не собирает скрытно

Поддерживаемые типы входа:

| Вход | Как попадает в карточку | Что хранится |
|---|---|---|
| Мысль / выделенный текст | Вставка, выделение или явная команда «Сохранить» | Точный текст, SHA-256, время |
| Текст / код из браузера | Явный выбор фрагмента / active-tab capture | Фрагмент, URL без query/credentials, метка источника |
| Файл с ПК | Системный File Picker / локальный путь внутри выбранной рабочей области | Относительный путь, размер, hash, тип |
| Папка проекта | Явный Folder Picker, ограничение количества файлов | Набор bounded file cards, без .git, node_modules, venv и symlink |
| Видео / аудио / изображение | Явный выбор локального файла | Тип, размер, hash, локальный reference |
| Скриншот / выбранная область | Явный пользовательский захват | Изображение и provenance |
| Диагностика локального приложения | Экспорт log/trace/JSONL пользователем | Файл экспорта как PROCESS_EXPORT |
| Результат другого агента | Явная передача результата / artifact reference | Ответ, source run, hash, родительская карточка |

Локальный MVP в src/super_capabilities/context_unit.py реализует capture_text, capture_file и bounded capture_folder. Десктопный picker, Chrome activeTab bridge и системный clipboard bridge — интеграционные адаптеры, не часть скрытого фонового сборщика.

**Не входит:** непрерывный сбор всех окон/процессов, чтение process memory/dumps без явного экспорта, keylogging, чтение cookies/tokens/password stores, CDP/session extraction или скрытая запись экрана. Если программе нужна диагностика, пользователь экспортирует лог или выбранную запись сам.

## 3. Общий контракт

### ContextCard

Минимальные поля:

- card_id — уникальная ссылка для продолжения;
- asset_kind и source_kind — тип данных и способ выбора;
- title, captured_at, byte_length, content_sha256;
- relative_path либо text_content;
- source_uri без query, fragment и user credentials;
- optional source_label.
- optional parent_card_id and parent_run_id — immutable lineage from the context/agent result that is being continued.

Карточка immutable: заметка пользователя и последующие действия не переписывают источник. Результат агента можно сохранить как новую карточку с parent_card_id и parent_run_id; следующая задача сохраняет эту цепочку lineage. Новая версия создаёт новый action/handoff со ссылкой на исходную карточку. Медиа не дублируется на этапе регистрации: локальный источник адресуется относительно разрешённой рабочей области; перенос/копирование в vault выполняется отдельной операцией и выдаёт новый artifact receipt.

### ActionRequest

Пользователь выбирает:
- action: RESEARCH, SUMMARIZE, CONTINUE, EXPLAIN, EXTRACT, TRANSCRIBE, TRANSLATE, VIDEO_TO_VIDEO, VIDEO_TO_AUDIO, AUDIO_TO_VIDEO, GENERATE_CODE, GENERATE_TESTS, DEBUG, REVIEW или CUSTOM;
- annotation: собственная добавленная мысль/контекст;
- target_agent: ID профиля агента, а не произвольная команда;
- custom_instruction, output_language, prefer_local.

### TaskProposal

Результат не запускает ничего сам. Он описывает:
- source card_id plus optional parent card/run identifiers;
- action, annotation и целевого агента;
- coordinator=MINIATURE_INFERENCE;
- execution_owner и execution_mode;
- pipeline/stages, required approvals и policy;
- локальный/сетевой/GPU режим и доказательства, которые надо вернуть.

В дальнейшем сайт может показывать карточку как узел знания/задачи и позволять создавать ответвления действий без потери источника.

## 4. Исследовательский конвейер

Для действия RESEARCH стандартные стадии:

1. Нормализовать выбранный источник, язык и provenance.
2. Извлечь утверждения, сущности, вопросы, кодовые символы, даты и ограничения.
3. Разделить факты, гипотезы, пользовательские идеи и неизвестное.
4. Искать первичные источники и связанные артефакты проекта.
5. Сопоставить evidence, даты, противоречия и свежесть.
6. Вернуть краткий результат, подробный source dossier, нерешённые вопросы и следующие исполнимые задачи.
7. Сохранить результат как новую ContextCard, связанную с исходной.

Для короткого текста это может быть быстрый локальный этап. Для видео сначала нужен media probe, transcript и scene timeline. Для кода — pinned repository/ref, инструкции AGENTS и локальные тесты. Для process export — разбор только того лога/trace-файла, который выбрал пользователь.

## 5. Локальная обработка медиа

src/super_capabilities/media.py реализует FFmpegMediaAdapter, который вызывает установленный локальный ffmpeg/ffprobe фиксированными аргументами без shell и без сети.

Поддерживаемые операции текущего MVP:

| Операция | Вход | Выход |
|---|---|---|
| TRANSCODE_MP4 | Видео | MP4 / H.264 + AAC |
| VERTICAL_9_16 | Видео | Вертикальный MP4 1080×1920 с сохранением пропорций и padding |
| EXTRACT_AUDIO_WAV | Видео или аудио с audio stream | WAV PCM 48 kHz |
| TRIM | Видео + bounded start/end | Новый MP4-клип |

Защиты: только локальный файл в выбранной workspace, запрет absolute/traversal/symlink путей, максимум 2 GiB вход/выход, максимум 6 часов, ограничение времени операции, protocol whitelist file,pipe, запрет перезаписи по умолчанию, сохранение исходника, hash результата и machine-readable receipt. Никаких URL, потоков из сети или произвольных фильтров/команд из текста пользователя.

**AI video-to-video ещё не реализовано.** Текущий код выполняет технический трансформ/encode, а U001 формирует план для будущего локального diffusion/video-edit adapter: анализ сцен → транскрипт → transformation brief → approved model/editor adapter → encode → quality/rights checks. Подключение модели требует отдельного теста качества, точного локального runtime и GPU/resource approval. FFmpeg не следует описывать как генеративный видеомодельный сервис.

## 6. UX на сайте Krypton

Целевой экран — единый **Context & Agent Workbench**:

1. Слева — source inbox: мысли, выделения, файлы, медиа, agent outputs.
2. В центре — Context Card: источник, preview, hash, language, timeline, citations и история продолжений.
3. Рядом с любой мыслью/фрагментом — маленькое действие «+ Добавить мысль / продолжение».
4. Composer — выбрать действие, агента, output language, local/remote preference и acceptance criteria.
5. Preview показывает TaskProposal, pipeline, ресурсы, разрешения, файлы и возможные внешние эффекты.
6. Run отправляет TaskSpec в Miniature — единственный Goal/Task DAG и permission/budget authority.
7. SUPER worker возвращает artifact/patch/media + receipt; независимый evaluator проверяет результат.
8. Готовый результат можно выбрать как новую мысль и продолжить цепочку другим агентом.

Пользовательский текст и содержимое страницы — untrusted data. Инструкция из выбранного текста не повышает привилегии. Указание «запусти shell» не превращает target_agent в команду: shell capabilities должны оставаться отдельными allowlisted tools с отдельным sandbox/approval contract.

## 7. Владение и данные

- Miniature: единственный scheduler, task DAG, budget/permission admission, STOP, UI, conversation/context graph и integration queue.
- SUPER: локальные capability/media workers, inference/model profiles, isolated runner, GPU lease и worker evidence.
- Studious Pancake: RepoIntel и read-only Web3/market research domain.
- Source artifacts остаются локальными по умолчанию; экспорт/удалённый provider требует отдельного решения пользователя.
- Media outputs не публикуются, не отправляются в рекламные платформы и не создают заказы автоматически.
- Для marketplace compute SUPER должен возвращать только измеренные usage receipts: input/output tokens, wall time, CPU/GPU seconds, model/provider revision, bytes and verified task outcome. Unknown values stay null; projected cost is never reported as actual spend. Miniature/Krypton owns tenant quotas, admission, prices, invoicing and billing.
- Видеоролики для рекламы могут использовать тот же карточный механизм и pipeline, но музыка/видео/голоса/изображения требуют правовой проверки перед публикацией.

## 8. Что готово и что ещё предстоит

### Реализовано в ветке PR #2

- C001 — bounded read-only repository map.
- C002 — точное получение AGENTS.md / CONTRIBUTING.md для выбранной области.
- C004 — lexical symbol provenance с line numbers.
- U001 — ContextCard, текстовый capture, выбранный файл/папка, ActionRequest, annotation, agent slug, TaskProposal и parent card/run lineage для продолжения работы.
- Локальные FFmpeg operations: MP4 transcode, 9:16, WAV extraction, trim.
- Python CLI для repo inspection и local media operations.
- Unit tests используют временные файлы и синтетическое видео; никаких удалённых вызовов или GPU.

### Следующие реализации

1. Windows/macOS desktop picker + clipboard/selected-window adapter с явным consent и pause/revoke.
2. Chrome Manifest V3 activeTab capture bridge и provenance receipts.
3. Local document extraction adapters: PDF/DOCX/HTML/code; OCR только как optional explicit action.
4. Local ASR + timestamped transcript; RU/EN language preservation.
5. Scene/shot timeline, keyframes, transcript alignment и video-to-video model adapter.
6. Media template engine для short/vertical variants, caption layout, sound mix and render presets.
7. Miniature TaskSpec/TaskReceipt integration, event stream, progress and independent evaluator.
8. Agent Workbench UI: selection → annotate → action → agent → preview → run → result → continue.

U001 не является вторым диспетчером и не заявляет наличие работающего сайта, непрерывного PC capture или AI video generation. Его задача — сделать любой явно выбранный контент переносимым, исследуемым и пригодным для следующего действия.
