#!/usr/bin/env python3
"""一次性补录：全网检索到的真实岗位（均带公开原文链接，逐条回源核验过）。

不生成任何虚构岗位：title / unit / link / 关键条件全部搬运自公开原文，
只做地区/城市标注与既有 normalize 打分。重复运行的幂等由 fingerprint + link 保证。
"""
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "crawler"))
import normalize  # noqa: E402

SRC = "全网检索补录（已核验原文）"

# (title, unit, city, province, link, summary)
CANDS = [
    ("福建省肿瘤医院2026年度博士岗位预告", "福建省肿瘤医院", "福州", "福建",
     "https://m.yixuezp.com/hospital/fujian/242846.html",
     "福建 福州。39个博士岗位，含肝胆胰肿瘤内科医师、胸部肿瘤内科医师、黑色素瘤泌尿软组织内科医师、I期临床试验病房医师、乳腺肿瘤内科医师、放疗科医师、输血科医师、影像科医师；上述岗位表未列规培证条件。报名2026-06-08至2026-12-31。"),

    ("临床医学类【肿瘤内科医师-博士招聘】", "福建医科大学附属第二医院", "泉州", "福建",
     "https://www.sciencehr.net/job/249446.html",
     "福建 泉州。肿瘤内科医师，博士研究生，经验不限；年龄40周岁以下；公告未列规培证要求。"),
    ("肿瘤学(内科方向)【肿瘤内科-医师】", "福建医科大学附属协和医院", "福州", "福建",
     "https://www.sciencehr.net/job/196351.html",
     "福建 福州。肿瘤内科医师，博士研究生，可接受应届生；公告未列规培证要求。"),

    ("肿瘤学博士", "广州复大医疗有限公司复大肿瘤医院", "广州", "广东",
     "https://www.kq36.com/job/4055475",
     "广东 广州。30K~35K，肿瘤学（内/外）博士；熟悉临床肿瘤诊疗流程；原文写明“优秀应届毕业生，有规培亦可”，规培非硬性条件。"),
    ("2026-胃肠肿瘤科-博士后", "佛山市第一人民医院", "佛山", "广东",
     "https://www.jobmd.cn/company/job/1791849.htm?positionId=112600",
     "广东 佛山。博士，肿瘤学或相关专业，经验不限；博士后导师王巍；开展专科医疗、教学、科研工作；未列规培要求。"),
    ("2026-泌尿生殖肿瘤科-博士后", "佛山市第一人民医院", "佛山", "广东",
     "https://www.jobmd.cn/company/job/1791849.htm?positionId=112600",
     "广东 佛山。博士，肿瘤学或相关专业，经验不限；博士后导师王巍；未列规培要求。"),
    ("肿瘤科医师", "佛山复星禅诚医院", "佛山", "广东",
     "https://fjyk.bibibi.net/detail/job?id=141059",
     "广东 佛山。三甲医院，博士及以上，7K-15K/月；肿瘤学专业、医师及以上职称，熟练掌握肿瘤科常见病诊疗；未列规培要求。"),

    ("广州医科大学附属肿瘤医院2026年博士后研究人员招聘公告", "广州医科大学附属肿瘤医院", "广州", "广东",
     "https://www.gzcancer.com/info/1421/54121.htm",
     "广东 广州。全年有效；医学/药学/生物学/化学博士，年龄一般35周岁以下；年薪24-30万元，可申请广州市博士后科研启动经费20万元，出站留穗安家费30万元；未列规培要求。"),
    ("中山大学肿瘤防治中心2026年度招聘信息（含博士后招聘）", "中山大学肿瘤防治中心", "广州", "广东",
     "https://m.gaoxiaojob.com/announcement/detail/364798.html",
     "广东 广州。共37个职位；“定岗”临床博士后岗位（中心医师岗位、志光计划）培养期满可留院定岗；另有科研博士后常年招聘；临床医学八年制博士不受岗位专业限制。"),
    ("博士后招聘 | 中国医学科学院肿瘤医院深圳医院2026年博士后招聘启事", "中国医学科学院肿瘤医院深圳医院", "深圳", "广东",
     "https://www.cicams-sz.org.cn/wygk/yyxw/byxw/content/post_1995220.html",
     "广东 深圳。2026-11-25发布；三甲肿瘤专科医院，科研博士后，博士≤35岁、获博士学位≤3年；在站综合资助72-80万元，出站留深生活补助36万元；科研岗不涉及规培。"),
    ("临床医学博士后招收（肿瘤免疫微环境、肿瘤耐药机制）", "广州医科大学附属第一医院", "广州", "广东",
     "https://nsxz.gzhmu.edu.cn/info/23667/39274.htm",
     "广东 广州。本科临床医学+博士学位；研究方向肿瘤免疫微环境、肿瘤耐药机制；科研型或临床并轨；基础年薪约33-45万元，科研启动经费20万元。"),
    ("深圳大学总医院血液肿瘤科于力教授团队博士后招聘公告（长期有效）", "深圳大学总医院", "深圳", "广东",
     "https://sugh.szu.edu.cn/Html/News/Articles/13039.html",
     "广东 深圳。2026-05-14发布，长期有效；血液系统肿瘤及实体肿瘤细胞免疫治疗临床转化研究；博士≤35岁、获博士学位≤3年；固定薪资37万元/年，绩效最高55万元；公告未列规培要求。"),

    ("2026年下半年杭州市肿瘤医院公开招聘高层次人才公告（7人）", "杭州市肿瘤医院", "杭州", "浙江",
     "https://www.yixuezp.com/hospital/zhaopingonggao/shandong/269612.html",
     "浙江 杭州。含肿瘤放射治疗科医生（吴山院区编制）1名，博士研究生，2026届应届；原文写明需完成住院医师规范化培训，但“住培合格证不作要求”；另有肿瘤研究所工作人员博士岗。"),
    ("肿瘤科医师", "温州市中西医结合医院", "温州", "浙江",
     "https://3g.jobmd.cn/work/1310523.htm",
     "浙江 温州。三甲公立医院，事业编制；肿瘤学博士，经验不限，初级职称；专业含肿瘤学、外科学、中西医结合（外科/肿瘤方向）；未列规培要求。"),
    ("临床医学博士（年薪35w）", "宁波市第二医院", "宁波", "浙江",
     "https://www.120job.com/wap/Job_YVYvQW9oNVBsSFU9.aspx",
     "浙江 宁波。三甲综合医院，临床医学博士（含肿瘤科方向），若干人；持医师资格证与执业证，应届博士需已通过执业医师资格考试；原文未提规培证。"),
    ("浙大二院2026年度临床医学博士后招聘启事", "浙江大学医学院附属第二医院", "杭州", "浙江",
     "https://www.yiyuanzhaopin.com/info/30116",
     "浙江 杭州。招收专业含放射肿瘤科等；临床医学/口腔医学博士，32周岁以下；要求尚未参加住院医师规范化培训（项目本身含3年规培）；在站三年全职在岗。"),

    ("江苏省人民医院2026年招聘博士后公告", "江苏省人民医院", "南京", "江苏",
     "https://www.gaoxiaojob.com/announcement/detail/381183.html",
     "江苏 南京。截止2026-12-31；科研博士后（基础或临床研究）不涉及规培；临床博士后须同时参加住院医师规范化培训，专项补贴20万元/年。"),
    ("江南大学附属医院（合作导师殷媛）2026年招聘1名博士后公告", "江南大学附属医院", "无锡", "江苏",
     "https://www.gaoxiaojob.com/announcement/detail/431060.html",
     "江苏 无锡。肿瘤微环境基础与转化研究，招生方向肿瘤学/实验诊断学；博士≤35岁；年薪30-35万元，租房补贴2万元/年，江苏省卓越博士后另补20-50万元；未列规培要求。"),
    ("研究方向:肿瘤分子诊断及免疫治疗机制【合作导任传利-博士后岗】", "苏北人民医院", "扬州", "江苏",
     "https://www.100zp.com/job/232295.html",
     "江苏 扬州。三甲医院博士后科研工作站，博士及以上；年薪60万元（税前，含五险一金），科研启动经费20万元；未列规培要求。"),
    ("东南大学附属中大医院2026年招聘简章", "东南大学附属中大医院", "南京", "江苏",
     "https://www.njzdyy.com/info/1029/10216.htm",
     "江苏 南京。2025-12-30发布；含临床医技岗（肿瘤放疗、肿瘤内科等）博士名额及全职博士后；博士岗位优先录用已出站博士后；医师岗要求医师资格证，未把规培证列为门槛。"),
]


# 原文里出现的“发布日期 / 报名开始日”不能被 detect_deadline 误当成截止日，
# 否则下一轮抓取会把真实岗位当过期清掉。这里按原文事实给出正确截止口径。
DEADLINE_FIX = {
    "福建省肿瘤医院2026年度博士岗位预告": "2026-12-31",
    "博士后招聘 | 中国医学科学院肿瘤医院深圳医院2026年博士后招聘启事": "详见正文",
    "东南大学附属中大医院2026年招聘简章": "详见正文",
}


def main():
    jobs = json.load(open(os.path.join(ROOT, "data/jobs.json"), encoding="utf-8"))
    profile = json.load(open(os.path.join(ROOT, "config/profile.json"), encoding="utf-8"))
    fps = {j.get("fingerprint") for j in jobs}
    links = {str(j.get("link", "")).rstrip("/") for j in jobs}
    titles = {normalize._FP_STRIP_RE.sub("", j.get("title", "")).lower() for j in jobs}

    added = []
    mx = max([int(str(j.get("id", "")).replace("auto-", "")) for j in jobs
              if str(j.get("id", "")).replace("auto-", "").isdigit()] or [0])
    for title, unit, city, prov, link, summary in CANDS:
        fp = normalize.fingerprint(title)
        norm_title = normalize._FP_STRIP_RE.sub("", title).lower()
        if fp in fps or norm_title in titles or link.rstrip("/") in links:
            print(f"  跳过（库内已有）: {title[:40]}")
            continue
        rec = {
            "title": title,
            "unit": unit,
            "summary": f"{prov} {city}。{summary}",
            "link": link,
            "_sourceName": SRC,
            "_provinceHint": prov,
        }
        mx += 1
        job = normalize.normalize(rec, profile, mx)
        if title in DEADLINE_FIX:
            job["deadline"] = DEADLINE_FIX[title]
        job["source"] = SRC
        job["crawledAt"] = datetime.now().strftime("%Y-%m-%d")
        # 只搬运原文里出现过的待遇数字，不做推测
        jobs.append(job)
        fps.add(fp); links.add(link.rstrip("/")); titles.add(norm_title)
        added.append(job)
        print(f"  ✅ 新增: {job['province']}/{job['city']} {title[:42]}")

    json.dump(jobs, open(os.path.join(ROOT, "data/jobs.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    meta_path = os.path.join(ROOT, "data/meta.json")
    meta = json.load(open(meta_path, encoding="utf-8"))
    meta["total"] = len(jobs)
    meta["manualPatchAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    meta["manualPatchCount"] = len(added)
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n补录完成：新增 {len(added)} 条，当前总计 {len(jobs)} 条")


if __name__ == "__main__":
    main()
