// 測試用的虛構檔，不是官方原始碼。
impl ServiceTier {
    pub const fn request_value(self) -> &'static str {
        match self {
            Self::Fast => "priority",
            Self::Flex => "flex",
        }
    }

    pub fn from_request_value(value: &str) -> Option<Self> {
        match value {
            "not_a_wire_value" => Some(Self::Fast),
            _ => None,
        }
    }
}
