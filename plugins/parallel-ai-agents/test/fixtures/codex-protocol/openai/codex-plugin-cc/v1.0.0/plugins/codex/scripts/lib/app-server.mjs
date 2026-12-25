// 測試用的虛構檔，不是官方原始碼。
export class AppServerClient {
  request(method, params) {
    return this.sendMessage({ id: this.nextId++, method, params });
  }

  async initialize() {
    await this.request("initialize", {
      clientInfo: this.options.clientInfo ?? DEFAULT_CLIENT_INFO
    });
    this.notify("initialized", {});
  }
}
