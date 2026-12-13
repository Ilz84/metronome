<!-- Управляемый блок metronome. Не редактируй вручную; обновляй ядро через установленный CLI или kit. -->

# AGENTS.md — маршрутизатор агента

**Первый шаг:** выполни `.metronome/metronome start` и следуй его выводу (`next:`); при
`NOT_READY` выполни `.metronome/metronome doctor` и не начинай работу до `READY`.

- Жёсткие правила: `.metronome/core/CORE.md`; специфика (команды, врата, горячие файлы):
  `.metronome/PROJECT.md`
<!-- metronome:profile-process -->
- Протокол процесса: карточки задач, волны и рекомендательные вердикты — см.
  `.metronome/core/CORE.md` и `.metronome/PROJECT.md`.
<!-- /metronome:profile-process -->
- Никогда: `force-push`; удаление защищённых веток; коммит секретов и личных
  конфигов; правка горячих файлов не Оркестратором.
