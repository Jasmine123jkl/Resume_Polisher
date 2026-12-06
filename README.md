# Resume_Polisher

写第一份简历，想不出「专业」说法时，可以先照平时聊天的方式讲一遍。Resume_Polisher 是一个简历措辞 Skill，把口述、零散笔记或简历初稿改成可以直接放进简历的句子。课程小组作业、社团、兼职、实习和工作经历都能用。没有岗位描述或业绩数字也可以开始。

## 改写示例

> **原话**　我在校图书馆做志愿者，帮忙把还回来的书按索书号放回去，还要把破损的单独挑出来交给值班馆员。没算过整理了多少本。
>
> **简历**　按索书号将归还图书分类上架，筛出破损图书并交给馆员处理。

「分类上架」写清了具体工作。「交给馆员处理」交代了异常情况是怎么接下去的。一句话已经能让读者理解这段志愿工作。

## 在 Codex 使用

1. 下载或克隆此仓库，将整个 `resume-polisher/` 文件夹复制到当前项目的 `.agents/skills/`，或复制到用户目录下的 `~/.agents/skills/` 供多个项目使用。
2. 打开 Codex，输入 `$resume-polisher` 和你想改的经历。新安装的 Skill 未显示时，可以重启 Codex。[Codex Skills 文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

```text
$resume-polisher 帮我把这段兼职经历改成一条中文简历。
我把每天的退货单整理好，看到订单号对不上的就单独记下来，然后发给店长。
```

有目标岗位时可附上岗位描述。想学怎么写，可以请它展示「原话、追问、确认事实、成稿」的过程。想写英文简历时，直接指定输出英文即可。

## 这个 Skill 怎么改

先从原话里找本人做过的动作和对象，再挑有用的细节写进去。能说清交付了什么、谁实际用了、作品得到了什么反馈，都值得考虑。信息少时，先改手里已有的内容，再问一句最有帮助的问题。词句写好后，把分工、数字、结果逐项对回原来的经历。

改写规则来自一轮简历写作语料整理，覆盖 55 份公开资料的 214 条记录，含 87 组改写对。对照中新增的数字、角色和结果提醒我们，每处细节都要回到经历本身确认。原始语料保留在研究底稿中，仓库内的示例均为自编。[耶鲁大学职业指导](https://ocs.yale.edu/resources/writing-impactful-resume-bullets/) · [宾夕法尼亚大学简历指南](https://careerservices.upenn.edu/channels/resume/)

[Skill 指令](resume-polisher/SKILL.md) · [五组改写示例](resume-polisher/references/examples.md)
