"""Orca deliveries as they reach UserPromptSubmit (Orca 1.4.319, fake ids). `%s` is the text somebody else wrote."""
RODAPE = "\n" + "\u2500" * 60 + "\n\n[Agent mail. Status never wakes: put where your work stands on your item.]"
MARCA = "tune-up-part-worker: 999 A"

SPEC = """You are working inside Orca, a multi-agent IDE. You are a dispatched worker.
Your coordinator's Orca session ID is: orca_session_id:00000000-0000-0000-0000-000000000001
Your task ID is: task_000000000001

The coordinator cannot see this chat. Reach it with the `orca orchestration` commands below:
=== CLI COMMANDS ===

```sh
  orca orchestration ask --from orca_session_id:0 --question '<your question>'
```

---

=== TASK ===
%s"""
REPLY = """\u2500\u2500\u2500\u2500 From: RUN:RUN_000000000001 (run:run_000000000001) (status) \u2500\u2500\u2500\u2500
Subject: Re: Question
%s
[Reply: orca orchestration reply --id msg_000000000001 --body '...']""" + RODAPE
RELATO = """\u2500\u2500\u2500\u2500 From: STRUCTWORKER_00000000-0000 (structworker_00000000-0000) (worker_done) \u2500\u2500\u2500\u2500
Subject: Probe 999 A done
%s
[Payload: {"taskId":"task_000000000001","dispatchId":"ctx_000000000001","outcome":"succeeded"}]""" + RODAPE
PERGUNTA = """\u2500\u2500\u2500\u2500 From: DISPATCH:CTX_000000000001 (dispatch:ctx_000000000001) (question) \u2500\u2500\u2500\u2500
Subject: Question
%s
[Payload: {"taskId":"task_000000000001","dispatchId":"ctx_000000000001","question":"...","options":[]}]""" + RODAPE
ESCALADA = """\u2500\u2500\u2500\u2500 From: STRUCTWORKER_00000000-0000 (structworker_00000000-0000) [HIGH] (escalation) \u2500\u2500\u2500\u2500
Subject: Worker stopped without reporting
%s
[Payload: {"taskId":"...","dispatchId":"...","handle":"...","stopReason":"finished"}]""" + RODAPE

CORREIO = {"reply": REPLY, "relato": RELATO, "pergunta": PERGUNTA, "escalada": ESCALADA}
ENTREGAS = dict(CORREIO, spec=SPEC)
