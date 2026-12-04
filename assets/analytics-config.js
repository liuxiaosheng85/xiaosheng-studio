/* 访问统计配置（默认关闭）。
 *
 * 不填 provider 就不会加载任何第三方脚本，站点保持零请求、零 Cookie。
 * 想启用时，选择一个服务并把 provider 改成对应值：
 *
 *   provider: "umami"       需要 host + websiteId（自建或 Umami Cloud）
 *   provider: "goatcounter" 需要 site，例如 "xiaosheng.goatcounter.com"
 *   provider: "plausible"   需要 domain，例如 "xiaosheng-studio.example.com"
 *   provider: "cloudflare"  需要 token（Cloudflare Web Analytics）
 *
 * 所有方案都不写 Cookie；检测到 Do Not Track / Global Privacy Control 时不会加载。
 */
window.XS_ANALYTICS = {
  provider: "none",

  // umami
  host: "https://umami.example.com",
  websiteId: "",

  // goatcounter
  site: "",

  // plausible
  domain: "",

  // cloudflare
  token: "",

  // 本地调试时设为 true，会在 console 打印加载与事件
  debug: false,
};
