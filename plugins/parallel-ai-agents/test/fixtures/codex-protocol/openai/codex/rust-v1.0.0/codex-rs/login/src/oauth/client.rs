// 測試用的虛構檔，不是官方原始碼。
impl<'a> OAuthClient<'a> {
    pub(crate) async fn exchange_code<T: DeserializeOwned>(&self) -> Result<T, OAuthError> {
        let parameters = vec![("code_verifier", self.verifier)];
        self.exchange(&parameters).await
    }

    pub(crate) async fn refresh<T: DeserializeOwned>(
        &self,
        grant: RefreshTokenGrant<'_>,
    ) -> Result<T, OAuthError> {
        let mut parameters = vec![
            ("grant_type", "refresh_token"),
            ("client_id", self.endpoint.client_id),
        ];
        if let Some(token) = grant.refresh_token {
            parameters.push(("refresh_token", token));
        }
        if let Some(resource) = grant.resource {
            parameters.push(("resource", resource));
        }
        self.exchange(&parameters).await
    }
}
