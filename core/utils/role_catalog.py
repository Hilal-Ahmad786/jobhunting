#!/usr/bin/env python3
"""The user's role catalog: grouped roles, search suggestions and Turkish equivalents.

Turkish job boards (Kariyer.net, Yenibiris, SecretCV, Bionluk) are searched with
Turkish titles - "Civil Engineer" finds almost nothing there, "İnşaat Mühendisi" does.
"""

from typing import Dict, List, Optional

from core.utils.location_data import normalize

ROLE_GROUPS: Dict[str, List[str]] = {
    "Web & software development": [
        "Full Stack Developer", "MERN Stack Developer", "Next.js Developer", "React Developer",
        "Frontend Developer", "Backend Developer", "Node.js Developer", "JavaScript Developer",
        "TypeScript Developer", "Web Developer", "Web Application Developer", "Python Developer",
        "Software Engineer", "Freelance Web Developer", "Founding Engineer", "Internal Tools Developer",
    ],
    "Mobile": ["React Native Developer", "Expo Developer", "Mobile App Developer"],
    "AI & automation": [
        "AI Engineer", "AI Application Developer", "AI Agent Developer", "LLM Integration Developer",
        "Generative AI Developer", "Chatbot Developer", "Prompt Engineer", "AI Automation Specialist",
        "Workflow Automation Specialist", "Automation Engineer", "Python Automation Developer",
        "Browser Automation Developer", "QA Automation Engineer", "AI Solutions Consultant",
        "AI Trainer", "RPA Specialist",
    ],
    "Data, scraping & integration": [
        "Web Scraping Developer", "Data Extraction Specialist", "Data Collection Engineer",
        "API Integration Developer", "E-commerce Integration Developer", "Data Analyst",
        "Python Data Engineer", "Business Intelligence Analyst", "Marketing Data Analyst",
    ],
    "CMS & e-commerce development": [
        "WordPress Developer", "Shopify Developer", "E-commerce Developer", "Webflow Developer",
        "OpenCart Developer",
    ],
    "SEO & analytics": [
        "SEO Specialist", "Technical SEO Specialist", "E-commerce SEO Specialist", "Local SEO Specialist",
        "SEO Content Strategist", "SEO Consultant", "International SEO Specialist", "Search Console Specialist",
        "GA4 Specialist", "Web Analytics Specialist", "Digital Analytics Specialist",
        "Google Tag Manager Specialist", "Conversion Tracking Specialist",
        "Conversion Rate Optimization Specialist",
    ],
    "Digital & performance marketing": [
        "Digital Marketing Specialist", "Digital Marketing Manager", "Growth Marketing Specialist",
        "Performance Marketing Specialist", "Google Ads Specialist", "PPC Specialist", "Paid Search Specialist",
        "Meta Ads Specialist", "Paid Social Specialist", "Content Marketing Specialist",
        "E-commerce Marketing Specialist", "Marketing Automation Specialist", "Lead Generation Specialist",
        "Social Media Manager", "Marketing Technologist",
    ],
    "E-commerce & web operations": [
        "Website Manager", "E-commerce Manager", "Marketplace Specialist", "Shopify Store Manager",
    ],
    "Project, account & sales": [
        "Digital Project Manager", "Web Project Manager", "E-commerce Project Manager", "SEO Project Manager",
        "Technical Project Manager", "Product Manager", "Digital Account Manager", "Technical Account Manager",
        "Client Success Manager", "Business Development Specialist", "Technical Sales Specialist",
        "Solutions Engineer", "Solutions Consultant", "Technical Consultant", "Technical Support Engineer",
        "Software Implementation Specialist",
    ],
    "Civil & construction": [
        "Civil Engineer", "Site Engineer", "Construction Engineer", "Technical Office Engineer",
        "Structural Engineer", "Quality Control Engineer", "Materials Engineer", "Laboratory Engineer",
        "Quantity Surveyor", "Cost Estimation Engineer", "Planning Engineer", "Project Control Engineer",
        "Construction Project Coordinator", "Construction Project Assistant",
    ],
    "Construction tech (rare fit)": [
        "BIM Automation Developer", "Computational Design Engineer", "Construction Technology Developer",
        "Digital Twin Developer", "Structural Health Monitoring Engineer", "Infrastructure Data Analyst",
        "Machine Learning Engineer Infrastructure",
    ],
    "Reconstruction, NGO & humanitarian": [
        "Structural Assessment Assistant", "Building Damage Assessment Engineer", "Seismic Risk Project Assistant",
        "Earthquake Reconstruction Engineer", "Reconstruction Project Engineer", "Disaster Recovery Project Assistant",
        "Shelter Project Assistant", "Humanitarian Programme Assistant", "NGO Project Assistant", "NGO Field Officer",
        "Emergency Response Assistant", "Community Liaison Officer", "Partnerships Assistant",
        "Volunteer Coordinator", "Humanitarian Logistics Assistant", "Multilingual Project Coordinator",
    ],
    "Languages, teaching & international": [
        "Turkish-Urdu Interpreter", "English-Urdu Interpreter", "Urdu Translator", "Localization Specialist",
        "Localization Engineer", "Multilingual Content Specialist", "Online Arabic Tutor",
        "Qur'anic Arabic Teacher", "Urdu Tutor", "Coding Instructor", "Technical Writer",
        "Pakistan-Türkiye Business Development Specialist", "International Client Coordinator",
        "Export Sales Assistant",
    ],
    "Research & academic": [
        "Research Assistant", "Research Engineer", "R&D Engineer", "Teaching Assistant",
    ],
}

# English role -> Turkish search term used on Turkish boards
TURKISH = {
    "Civil Engineer": "İnşaat Mühendisi", "Construction Engineer": "İnşaat Mühendisi",
    "Site Engineer": "Şantiye Mühendisi", "Technical Office Engineer": "Teknik Ofis Mühendisi",
    "Structural Engineer": "Statik Mühendisi", "Quality Control Engineer": "Kalite Kontrol Mühendisi",
    "Materials Engineer": "Malzeme Mühendisi", "Laboratory Engineer": "Laboratuvar Mühendisi",
    "Quantity Surveyor": "Metraj Uzmanı", "Cost Estimation Engineer": "Maliyet ve Keşif Mühendisi",
    "Planning Engineer": "Planlama Mühendisi", "Project Control Engineer": "Proje Kontrol Mühendisi",
    "Construction Project Coordinator": "İnşaat Proje Koordinatörü",
    "Earthquake Reconstruction Engineer": "Deprem Sonrası Yapı Mühendisi",
    "Building Damage Assessment Engineer": "Hasar Tespit Mühendisi",
    "Full Stack Developer": "Full Stack Yazılım Geliştirici",
    "MERN Stack Developer": "MERN Stack Yazılım Geliştirici",
    "Frontend Developer": "Frontend Geliştirici", "Backend Developer": "Backend Geliştirici",
    "React Developer": "React Geliştirici", "Node.js Developer": "Node.js Geliştirici",
    "Web Developer": "Web Geliştirici", "Python Developer": "Python Geliştirici",
    "Software Engineer": "Yazılım Mühendisi", "WordPress Developer": "WordPress Geliştirici",
    "Shopify Developer": "Shopify Geliştirici", "E-commerce Developer": "E-ticaret Yazılımcısı",
    "Mobile App Developer": "Mobil Uygulama Geliştirici", "React Native Developer": "React Native Geliştirici",
    "AI Engineer": "Yapay Zeka Mühendisi", "Data Analyst": "Veri Analisti",
    "Business Intelligence Analyst": "İş Zekası Analisti",
    "QA Automation Engineer": "Test Otomasyon Mühendisi",
    "Technical Support Engineer": "Teknik Destek Mühendisi",
    "SEO Specialist": "SEO Uzmanı", "Technical SEO Specialist": "Teknik SEO Uzmanı",
    "Digital Marketing Specialist": "Dijital Pazarlama Uzmanı",
    "Digital Marketing Manager": "Dijital Pazarlama Müdürü",
    "Performance Marketing Specialist": "Performans Pazarlama Uzmanı",
    "Google Ads Specialist": "Google Ads Uzmanı", "PPC Specialist": "Google Ads Uzmanı",
    "Meta Ads Specialist": "Meta Ads Uzmanı", "Social Media Manager": "Sosyal Medya Uzmanı",
    "Content Marketing Specialist": "İçerik Pazarlama Uzmanı",
    "Growth Marketing Specialist": "Büyüme Pazarlama Uzmanı",
    "E-commerce Manager": "E-ticaret Yöneticisi", "E-commerce Marketing Specialist": "E-ticaret Pazarlama Uzmanı",
    "Marketplace Specialist": "Pazaryeri Uzmanı",
    "Digital Project Manager": "Dijital Proje Yöneticisi", "Technical Project Manager": "Teknik Proje Yöneticisi",
    "Product Manager": "Ürün Yöneticisi", "Business Development Specialist": "İş Geliştirme Uzmanı",
    "Client Success Manager": "Müşteri Başarı Yöneticisi",
    "Technical Sales Specialist": "Teknik Satış Uzmanı",
    "Urdu Translator": "Urduca Tercüman", "Turkish-Urdu Interpreter": "Urduca Tercüman",
    "English-Urdu Interpreter": "Urduca Tercüman", "Localization Specialist": "Yerelleştirme Uzmanı",
    "Research Assistant": "Araştırma Görevlisi", "Technical Writer": "Teknik Yazar",
    "NGO Project Assistant": "STK Proje Asistanı",
    "Humanitarian Programme Assistant": "İnsani Yardım Program Asistanı",
    "Export Sales Assistant": "İhracat Satış Asistanı",
    "Web Scraping Developer": "Web Scraping Geliştirici",
}

_TR_BY_NORM = {normalize(k): v for k, v in TURKISH.items()}


def all_roles() -> List[str]:
    seen, out = set(), []
    for roles in ROLE_GROUPS.values():
        for role in roles:
            if role.lower() not in seen:
                seen.add(role.lower())
                out.append(role)
    return out


def turkish_for(keywords: str) -> Optional[str]:
    """Turkish equivalent for a role, if we know one (exact role name, else contained role)."""
    key = normalize(keywords)
    if key in _TR_BY_NORM:
        return _TR_BY_NORM[key]
    best = None
    for role_norm, tr in _TR_BY_NORM.items():
        if role_norm in key and (best is None or len(role_norm) > len(best[0])):
            best = (role_norm, tr)
    return best[1] if best else None


# Turkish -> English (reverse of TURKISH). Several roles share a Turkish title; first wins.
_EN_BY_NORM: Dict[str, str] = {}
for _en, _tr in TURKISH.items():
    _EN_BY_NORM.setdefault(normalize(_tr), _en)


def english_for(keywords: str) -> Optional[str]:
    """English role for a Turkish search ("insaat muhendis" -> "Civil Engineer"), tolerant of word endings."""
    q = normalize(keywords).split()
    if not q:
        return None
    best = None
    for tr_norm, en in _EN_BY_NORM.items():
        words = tr_norm.split()
        # every typed word must be the start of some word of the Turkish title (muhendis ~ muhendisi)
        if all(any(w.startswith(t) for w in words) for t in q) and len(q) >= min(2, len(words)):
            score = len(q) / len(words)
            if best is None or score > best[0]:
                best = (score, en)
    return best[1] if best else None
