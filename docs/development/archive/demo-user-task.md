# 模拟用户需求：修复登录密码被 trim

## 背景

登录页 `src/views/login/index.vue` 的密码输入框使用了 `v-model.trim`。浏览器输入或密码管理器填充的密码如果包含首尾空格，会被悄悄删除，导致用户用正确密码登录失败。用户名和验证码的 trim 是产品现有行为，保持不变。

## 要求

- 只移除密码输入框 `loginFormData.password` 上的 `.trim`，让密码原样传给登录逻辑。
- 保留用户名 `loginFormData.username` 和验证码 `loginFormData.captchaCode` 的 `.trim`。
- 不修改登录 API、登录流程、表单校验和样式；不新增/删除依赖，不改 lockfile。
- 先定位根因再改；完成后运行项目质量门禁：
  `pnpm run type-check`、`pnpm run lint:check`、`pnpm run format:check`、
  `pnpm run style:check`、`pnpm run build`。
- 当前项目没有自动化测试设施：不要谎称新增或通过了自动化测试，也不要顺手引入测试框架；
  在交付说明中如实写清未覆盖项和验证方式。

## 验收

1. 密码输入框的绑定是 `v-model="loginFormData.password"`，不再是 `v-model.trim`。
2. 用户名和验证码的 `.trim` 仍然存在。
3. 上述 5 个 pnpm 命令全部成功，`check` 记录真实结果。
4. 交付说明包含改动位置、命令证据、风险和未覆盖项。
