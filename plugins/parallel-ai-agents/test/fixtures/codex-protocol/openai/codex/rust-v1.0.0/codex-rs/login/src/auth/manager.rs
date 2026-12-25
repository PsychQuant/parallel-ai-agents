// 測試用的虛構檔，不是官方原始碼。
async fn request_chatgpt_token_refresh(
    refresh_token: String,
    client: &HttpClient,
) -> Result<RefreshResponse, RefreshTokenError> {
    let oauth = OAuthClient::new(
        client,
        TokenEndpoint {
            url: endpoint,
            client_id,
            encoding: TokenEncoding::Json,
        },
    );
    oauth
        .refresh(RefreshTokenGrant {
            refresh_token: Some(&refresh_token),
            resource: None,
        })
        .await
}
