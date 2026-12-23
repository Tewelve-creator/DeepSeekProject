# GitFlow 分支管理规范

## 1. 分支模型

```
main ──────●──────────────●────►   稳定版本,只接受来自 dev 的 Pull Request
            \          (PR)
dev ─────────●───●────●───●─────►   集成分支,只接受 feature 分支合并
              \ /    \ /
feature/01    feature/02 ...        任务分支,从 dev 切出,完成即合回
```

| 分支 | 作用 | 允许的操作 |
|------|------|-----------|
| `main` | 生产/验收分支 | **禁止直接修改、提交、推送、删除**;仅 PR 合并 |
| `dev` | 日常集成分支 | 仅接受 `feature/*` 的 `--no-ff` 合并 |
| `feature/<序号>-<主题>` | 单个开发任务 | 自由提交;完成后合并回 dev 并删除本地分支 |

## 2. 命名规范

- feature 分支:`feature/01-scaffold`、`feature/02-auth`、`feature/03-chat`、
  `feature/04-docker`、`feature/05-polish`
- 提交信息:`<类型>: <描述>`,类型取
  `feat / fix / docs / refactor / chore / style / test`(Conventional Commits 中文适配),
  例:`feat: 新增用户注册接口,密码bcrypt加密`

## 3. Agent 必须遵守的铁律

1. 任何时刻不得在 `main` 上执行 `checkout 修改 / commit / merge / push / delete`。
2. 每个开发任务开始前:`git checkout dev && git pull`,再
   `git checkout -b feature/NN-<topic>`。
3. 任务内小步提交,一次提交只做一件事;推送仅限 feature 与 dev 分支。
4. 任务完成并本地验证通过后:`git checkout dev && git merge --no-ff feature/NN-<topic>`,
   保留合并节点便于展示任务边界。
5. 全部任务完成后由人工推送 `dev`,并在 GitHub 发起 `dev → main` 的 Pull Request;
   Agent 不得代替人合并 main。

## 4. GitHub 远端保护配置(作业要求 5 分,需在网页端操作)

仓库 Settings → Branches → **Add branch protection rule**,分支名填 `main`:

- [x] Account and organization admin repositories can bypass → 保持默认
- [x] **Do not allow deletions**(防止删除 main)
- [x] **Require a pull request before merging**(合并必须走 PR)
- [ ] Require status checks(可选,无 CI 时不勾)

用 gh CLI 一次配置(已登录时):

```bash
gh api -X PUT repos/{owner}/{repo}/branches/main/protection \
  -H "Accept: application/vnd.github+json" \
  -f 'required_pull_request_reviews.required_approving_review_count=0' \
  -f 'required_status_checks.strict=false' \
  -f 'required_status_checks.contexts=[]' \
  -f enforce_admins=true \
  -F 'restrictions=null'
```

> 注:`gh` 未登录时请按上方网页路径手工设置;`enforce_admins=true`
> 可防止仓库管理员直接推送/删除 main,即"不允许删除、推送,合并需 PR"。

## 5. 标准工作流命令速查

```bash
# 开始一个任务
git checkout dev
git checkout -b feature/02-auth
# ...开发、提交...
git add -A && git commit -m "feat: 用户登录注册接口"

# 完成并合并回 dev(保留任务合并节点)
git checkout dev
git merge --no-ff feature/02-auth -m "merge: 合并 feature/02-auth(登录注册)"
git branch -d feature/02-auth

# 项目完成后(人工)
git push origin dev
# GitHub 网页:Compare & pull request(dev → main)→ 审核 → Merge
```
