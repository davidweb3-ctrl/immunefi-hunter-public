# 项目数据

`projects/` 目录中的真实项目分析、攻击假设、验证结果和运行状态默认只保留在本地，不进入公开仓库。公开版本只保留本说明、模板和经过合规确认的脱敏案例。

## projects.csv 格式

```csv
name,url,chain,notes
ProtocolA,https://immunefi.com/bounty/protocola/,ethereum,
ProtocolB,https://immunefi.com/bounty/protocolb/,arbitrum,高赏金
```

- `name`: 项目名称
- `url`: Immunefi bounty 页面 URL
- `chain`: 主链（ethereum, arbitrum, base 等）
- `notes`: 可选备注

## 立项包目录

每个项目立项后，在 `projects/<project-id>/` 下存放：
- project-intake.md
- source-inventory.csv
- contract-map.json
- design-claims.md
- **duplicate-matrix.md**（从 [`_template/duplicate-matrix.md`](_template/duplicate-matrix.md) 复制；**P1.3 后、P1.4 前**填写初版）
- **discovery-metrics.md**（从 [`_template/discovery-metrics.md`](_template/discovery-metrics.md) 复制；用于发现概率和过程质量监控）
- behavior-paths.md
- hard-guarantees.md
- glossary.md
- relations.md
