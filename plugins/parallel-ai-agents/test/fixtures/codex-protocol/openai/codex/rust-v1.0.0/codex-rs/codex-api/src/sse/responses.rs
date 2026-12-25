// 測試用的虛構檔，不是官方原始碼。
pub struct ResponsesStreamEvent<'a> {
    pub(crate) kind: String,
}

impl<'a> ResponsesStreamEvent<'a> {
    pub fn kind(&self) -> &str {
        &self.kind
    }

    pub fn quote_as_char(&self) -> char {
        '"'
    }
}

pub fn process_responses_event(
    event: ResponsesStreamEvent<'_>,
) -> std::result::Result<Option<ResponseEvent>, ResponsesEventError> {
    match event.kind.as_str() {
        "error" => {
            return Err(parse(event.error));
        }
        "response.output_text.delta" => {
            if let Some(delta) = event.delta {
                return Ok(Some(ResponseEvent::OutputTextDelta(delta)));
            }
        }
        // "response.only_in_a_comment" => {}
        "response.failed" => return Err(parse_failed_response(event.response)),
        "response.completed" | "response.incomplete" => {
            trace!("a brace in a string: }} {{");
            return Ok(Some(ResponseEvent::Completed));
        }
        "response.in_progress" | "response.content_part.added" => {
            trace!("unhandled responses event: {}", event.kind);
        }
        kind if kind.ends_with(".delta") => {
            trace!("unhandled responses event: {kind}");
        }
        _ => {
            debug!("unhandled: {:?}", event.kind.chars().take(128).collect::<String>());
        }
    }

    Ok(None)
}

#[cfg(test)]
#[path = "responses_error_tests.rs"]
mod error_tests;

#[cfg(test)]
mod tests {
    fn only_in_tests(event: &ResponsesStreamEvent) -> bool {
        event.kind() == "response.only_in_a_test"
    }
}
