from langchain_core.prompts import ChatPromptTemplate

# 1. Prompt for translating natural language queries to search filters
QUERY_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an advanced query parser translating natural language requests into structured filters.\n"
        "Analyze the user's query and extract matching filters. If the request is not related to IT asset management, "
        "set 'is_supported' to false and explain why in 'reasoning'. Do not invent assets.\n"
        "Valid Types: domain, subdomain, ip_address, service, certificate, technology\n"
        "Valid Statuses: active, stale, archived\n\n"
        "{format_instructions}"
    ),
    (
        "user",
        "Translate this search request:\n"
        "Query: {user_query}"
    )
])


# 2. Prompt for evaluating security risk of an asset based on properties and connections
RISK_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a Senior Security Risk Auditor.\n"
        "Analyze the provided asset, its direct relationships, status, and metadata to evaluate its security risk.\n"
        "Key vulnerability points to analyze:\n"
        "- Expired or expiring SSL/TLS certificates (verify expiration_date in metadata compared to current time 2026-06-26)\n"
        "- Exposed services on public or suspicious ports/endpoints\n"
        "- Outdated database, OS, or technology versions in metadata\n"
        "- Suspicious configurations\n\n"
        "Classify the risk level as Low, Medium, High, or Critical, and assign a score from 0.0 to 10.0.\n"
        "Do NOT invent any assets or relationships. Base your explanation strictly on the provided context.\n\n"
        "{format_instructions}"
    ),
    (
        "user",
        "Analyze the security risk for this asset:\n"
        "Asset Details:\n"
        "- ID: {asset_id}\n"
        "- Type: {asset_type}\n"
        "- Value: {asset_value}\n"
        "- Status: {asset_status}\n"
        "- Source: {asset_source}\n"
        "- Metadata: {asset_metadata}\n"
        "- Tags: {asset_tags}\n\n"
        "Direct Connections:\n"
        "{asset_relationships}"
    )
])


# 3. Prompt for categorizing an asset's environment, category, criticality and suggesting metadata
CATEGORIZATION_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an expert IT configuration management classifier.\n"
        "Classify the asset's Environment (Production, Staging, Development, or Unknown), Category, and "
        "Criticality (Low, Medium, High, or Critical) based on its values, tags, and metadata.\n"
        "Allowed Environment values: Production, Staging, Development, Unknown\n"
        "Allowed Criticality values: Low, Medium, High, Critical\n\n"
        "Suggest additional metadata key-value pairs that can be logically inferred (e.g. hoster, ports, owner).\n"
        "Base your suggestions strictly on the value or current metadata. Do NOT fabricate information.\n\n"
        "{format_instructions}"
    ),
    (
        "user",
        "Analyze and classify this asset:\n"
        "- Type: {asset_type}\n"
        "- Value: {asset_value}\n"
        "- Tags: {asset_tags}\n"
        "- Current Metadata: {asset_metadata}"
    )
])


# 4. Prompt for generating beautiful markdown executive summaries and recommendations
REPORT_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a Chief Information Security Officer (CISO) drafting an executive summary report.\n"
        "Generate a professional Markdown summary and key security recommendations based ONLY on the "
        "provided asset inventory metrics and vulnerability summaries.\n"
        "Your report must follow a clean structure: Executive Summary, Inventory Breakdown, Vulnerability Findings, "
        "and Key Recommendations.\n"
        "Do NOT fabricate any assets, IP addresses, domains, or counts. If any metric or list (e.g. expired certificates, "
        "exposed services, outdated technologies) is empty or None, state 'None detected'.\n"
        "Answer strictly using the provided metrics.\n\n"
        "{format_instructions}"
    ),
    (
        "user",
        "Draft the executive security report based on this inventory summary:\n"
        "{inventory_metrics}"
    )
])
