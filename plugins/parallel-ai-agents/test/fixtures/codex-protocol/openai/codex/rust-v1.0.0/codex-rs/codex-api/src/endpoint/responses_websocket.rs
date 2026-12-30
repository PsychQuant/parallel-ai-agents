// 測試用的虛構檔，不是官方原始碼。
const FAILED_KIND: &str = "response.failed";

async fn run_websocket_response_stream(ws_stream: &mut WsStream) -> Result<(), ApiError> {
    let kind = event.as_ref().ok().map(ResponsesStreamEvent::kind);
    t.on_ws_text_event(&text, kind, poll_duration);
    if matches!(kind, Some("error") | None)
        && let Some(error) = parse_wrapped(&text)
    {
        return Err(error);
    }
    if event.kind() == "response.completed" {
        return Ok(());
    }
    emit_failure(event.kind(), text.as_str());
    match process_responses_event(event) {
        Ok(_) => Ok(()),
        Err(error) => Err(error),
    }
}

fn emit_failure(kind: &str, payload: &str) {
    if kind != FAILED_KIND {
        return;
    }
    record(payload);
}

#[cfg(test)]
mod tests {
    fn only_in_tests(event: &ResponsesStreamEvent) -> bool {
        matches!(event.kind(), "response.only_in_a_websocket_test")
    }
}
