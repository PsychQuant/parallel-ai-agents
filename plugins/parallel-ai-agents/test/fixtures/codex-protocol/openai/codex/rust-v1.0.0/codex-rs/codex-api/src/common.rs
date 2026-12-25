// 測試用的虛構檔，不是官方原始碼：只重現 codex-protocol-conformance.py 要認得的寫法。
use serde::Serialize;

#[derive(Debug, Serialize, Clone, PartialEq)]
pub struct Reasoning {
    #[serde(
        skip_serializing_if = "Option::is_none",
        serialize_with = "serialize_reasoning_effort"
    )]
    pub effort: Option<ReasoningEffortConfig>,
}

#[derive(Debug, Serialize, Clone, PartialEq)]
pub enum TextFormatType {
    JsonSchema,
}

#[derive(Debug, Serialize, Clone, PartialEq)]
pub struct TextFormat {
    /// raw identifier：線路上的名稱是 `type`
    pub r#type: TextFormatType,
    pub schema: Value,
}

#[derive(Debug, Serialize, Clone, PartialEq)]
pub struct TextControls {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub format: Option<TextFormat>,
}

/// 同一個檔裡的另一個 struct，不是 Responses 請求的一部分。
#[derive(Debug, Serialize)]
pub struct MemorySummarizeInput {
    pub not_a_request_field: String,
}

#[derive(Debug, Serialize, Clone, PartialEq)]
pub struct ResponsesApiRequest {
    // pub commented_out: String,
    pub model: String,
    #[serde(rename = "input")]
    pub renamed_in_rust: Vec<ResponseItem>,
    #[serde(skip)]
    pub never_sent: HashMap<String, String>,
    pub reasoning: Option<Reasoning>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub text: Option<TextControls>,
}

/// WebSocket 那條路送的同一份請求。
#[derive(Debug, Serialize)]
pub struct ResponseCreateWsRequest<'a> {
    pub model: &'a str,
    pub input: &'a [ResponseItem],
    pub reasoning: Option<&'a Reasoning>,
}
