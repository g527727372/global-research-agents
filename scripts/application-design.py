"""Shared, accessible application-first presentation for both language editions."""
import html

ORIGIN = 'https://open-science-agents.wakingflint8.chatgpt.site'

def presentation(taxonomy, lang='en', standalone=False):
    zh = lang == 'zh'
    def tr(en, cn): return cn if zh else en
    def e(value): return html.escape(str(value), quote=True)
    roots = {r['id']: r for r in taxonomy['roots']}
    themes = {r['id']: r for r in taxonomy['themes']}
    base = '/zh/microtasks/' if zh else '/microtasks/'
    target = '#library' if standalone else '#tasks'
    cards = []
    featured = [
        ('L', 'life', tr('Understand life. Extend what is possible.', '理解生命，探索更多可能。'), tr('Genes, cellular mechanisms and organ support.', '从基因、细胞机制，到发育与器官支持。'), ['L02', 'L04', 'L09']),
        ('E', 'energy', tr('Power a more capable world.', '为未来，寻找新的能量。'), tr('Batteries, fusion and energy systems.', '从高性能电池，到聚变与能源系统。'), ['E03', 'E04', 'E02']),
        ('S', 'space', tr('Explore the limits of space and time.', '探索宇宙与时空的边界。'), tr('Cosmic observations and the physics of possibility.', '从宇宙观测，到时空设想的物理条件。'), ['S02', 'S08', 'S09']),
    ]
    for root, image, title, description, ids in featured:
        theme_links = ''.join(f'<a href="{base}?theme={i}#library" data-explore-theme="{i}">{e(themes[i]["name"])}</a>' for i in ids)
        caption = tr('Concept illustration', '概念插画') if root == 'S' else tr('Scientific illustration', '科学主题插画')
        cards.append(f'<article class="purpose-card"><a class="purpose-image" href="{base}?application={root}#library" data-explore-application="{root}" aria-label="{e(roots[root]["name"])}"><img src="/illustrations/{image}-v9.webp" width="1200" height="800" loading="lazy" alt="{e(title)}"><span>{caption}</span></a><div class="purpose-copy"><p class="purpose-label">{e(roots[root]["name"])}</p><h3><a href="{base}?application={root}#library" data-explore-application="{root}">{e(title)}</a></h3><p>{e(description)}</p><div class="purpose-themes">{theme_links}</div></div></article>')
    root_links = ''.join(f'<a href="{base}?application={r["id"]}#library" data-explore-application="{r["id"]}">{e(r["name"])}</a>' for r in taxonomy['roots'])
    applications = f'<section id="applications" class="applications section"><div class="application-heading"><div><p class="eyebrow">{tr("BIG PURPOSES. SMALL, VERIFIABLE STEPS.", "从大目标，到可复核的一小步")}</p><h2>{tr("What would you like to make possible?", "你想探索怎样的可能？")}</h2></div><p>{tr("13 application categories. 96 directions. Choose a purpose, then find a question you can move forward.", "13 个应用大类，96 个用途方向。从一个关心的目标，找到你能推进的具体问题。")}</p></div><div class="purpose-grid">{"".join(cards)}</div><div class="all-purposes"><p>{tr("Explore every purpose", "探索全部潜在用途")}</p><div class="purpose-links">{root_links}</div></div><p class="application-caveat">{tr("Application links describe potential value. Each task records its immediate output and the evidence still needed; speculative spacetime concepts are marked in the details.", "用途关联表示潜在价值。每题分别说明当前产出与仍缺的验证；时空设想在详情中单独标记。")}</p></section>'
    count_id = 'catalogue-count' if standalone else 'hero-task-count'
    hero = f'<section class="hero discovery-hero"><div class="hero-words"><p class="eyebrow">OPEN SCIENCE. SHARED CURIOSITY.</p><h1>{tr("Big questions.<br><em>One shared next step.</em>", "科学的大问题。<br><em>从共同的一小步开始。</em>")}</h1><p class="hero-copy">{tr("From the origins of life to the geometry of spacetime. Find a precise question, bring your agent, and leave evidence the next researcher can build on.", "从生命的起源，到时空的几何。找到一个明确的小问题，带上你的 Agent，把可复核的证据留给下一位探索者。")}</p><div class="hero-actions"><a class="button primary" href="#applications">{tr("Explore by purpose", "按潜在用途探索")}</a><a class="button outline" href="{target}">{tr("Find a question", "直接查找问题")}</a></div><p class="hero-note"><span id="{count_id}">21,948</span> {tr("claimable work items · 70 scientific domains", "项可领取工作 · 70 个科学方向")}</p></div><figure class="hero-art"><img src="/illustrations/space-v9.webp" width="1200" height="800" fetchpriority="high" alt="{tr("Concept illustration of light and a curved spacetime grid", "光线与弯曲时空网格的概念插画")}"><figcaption>{tr("THE GEOMETRY OF POSSIBILITY", "探索可能性的边界")}<span>{tr("Concept illustration · not a physical simulation", "概念插画 · 非物理模拟")}</span></figcaption></figure></section>'
    return hero, applications
