import re
import json
import os

def parse_snapshot():
    filepath = r"c:\Users\sachi\OneDrive\Desktop\YEAR 3\Research Opportunity\QA system\snapshot-page.md"
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # The content is a single string. We can try to split by known fields to extract the resources.
    # The fields are: Author:, ResourceFormat:, Theme and SubTheme:, Individual Characteristics:, Resource Type:, Adoption Readiness Level:, Sector:, Evaluation Link:
    
    # We can use regex to find all matches
    pattern = re.compile(
        r"(.*?)" # Title
        r"(?:Author:\s(.*?))?"
        r"ResourceFormat:\s(.*?)"
        r"Theme and SubTheme:\s(.*?)"
        r"Individual Characteristics:\s(.*?)"
        r"Resource Type:\s(.*?)"
        r"Adoption Readiness Level:\s(.*?)"
        r"Sector:\s(.*?)"
        r"Evaluation Link:\s(http[^\s]*)(?=\s|$)",
        re.IGNORECASE | re.DOTALL
    )

    resources = []
    # However, sometimes a resource might not have an Evaluation Link, or we might need a simpler split.
    # Let's split by "Evaluation Link: http..." to isolate blocks, then parse backwards.
    links_matches = list(re.finditer(r"Evaluation Link:\s(https?://[^\s]+)", content))
    
    if not links_matches:
        print("No resources found via Evaluation Link regex.")
        return []

    start = 0
    for match in links_matches:
        block = content[start:match.end()]
        start = match.end()
        
        # parse the block
        res = {}
        res['Evaluation Link'] = match.group(1).strip()
        
        fields = ["Sector", "Adoption Readiness Level", "Resource Type", "Individual Characteristics", "Theme and SubTheme", "ResourceFormat", "Author"]
        
        for i in range(len(fields)):
            curr_field = fields[i]
            # find last occurrence of curr_field + ":"
            idx = block.rfind(curr_field + ":")
            if idx != -1:
                # the content from idx+len(curr_field)+1 to the end of block is the value
                val = block[idx + len(curr_field) + 1:].strip()
                res[curr_field] = val
                block = block[:idx]
            # else field is missing
        
        res['title'] = block.strip()
        resources.append(res)
        
    return resources

def main():
    resources = parse_snapshot()
    if not resources:
        return
        
    for idx, r in enumerate(resources):
        r['id'] = str(idx + 1)
        r['url'] = r.get('Evaluation Link', '')
        
    os.makedirs(r"c:\Users\sachi\OneDrive\Desktop\YEAR 3\Research Opportunity\QA system\data", exist_ok=True)
    with open(r"c:\Users\sachi\OneDrive\Desktop\YEAR 3\Research Opportunity\QA system\data\resources.json", "w", encoding='utf-8') as f:
        json.dump(resources, f, indent=2)
    print(f"Parsed {len(resources)} resources out to resources.json")

if __name__ == "__main__":
    main()
