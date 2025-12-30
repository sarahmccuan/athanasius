import boto3
import json
import sys
import os
from pathlib import Path
from botocore.config import Config

boto_config = Config(
    read_timeout=300 # 5min
)

bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1', config=boto_config)

def read_file(file_path):
    try: 
        with open(file_path, 'r+', encoding='utf-8') as f:
            text = f.read()
    except:
        print('Error: ' + str(sys.exc_info()[0]))
    return text

def get_claude_response(claude_prompt_content):
    model_id = "arn:aws:bedrock:us-east-1:511398855118:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
    
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 16000,
        "messages": [
            {"role": "user", "content": claude_prompt_content}
        ]
    })
    
    response = bedrock_runtime.invoke_model(
        modelId=model_id,
        body=body
    )
    
    return json.loads(response['body'].read())

def write_response_to_ouput_file(response, output_path):
    # with open('outputs/greek_output.tex', 'w', encoding="utf-8") as f:
    with open(output_path, 'w', encoding="utf-8") as f:
        # response = get_claude_response(claude_prompt_content=greek_prompt_content)
        # print(response)
        f.write(response['content'][0]['text'])

def construct_claude_prompt(input_file):
    prompt_text = read_file('bedrock_context/prompt.txt')
    template_text = read_file('bedrock_context/template.tex')
    glossary_text = read_file('bedrock_context/glossary.txt')
    greek_text = read_file(input_file)

    greek_prompt_content = f"""
    PROMPT: {prompt_text}

    TEXT TO ANALYZE: {greek_text}

    GLOSSARY: {glossary_text}

    OUTPUT TEMPLATE: {template_text}
    """
    return(greek_prompt_content)

def process_section_range(start_num, end_num):
    """Process a range of sections from start_num to end_num (inclusive)."""
    file_paths = [f"sections/section{str(i).zfill(2)}.txt" for i in range(start_num, end_num+1)]
    
    for input_file in file_paths:
        if not os.path.exists(input_file):
            print(f"Warning: {input_file} does not exist, skipping...")
            continue
        
        filestem = Path(input_file)
        output_filename = 'bedrock_outputs/' + str(filestem.stem) + '.tex'
        
        print(f"Processing {input_file} -> {output_filename}")
        prompt = construct_claude_prompt(input_file)
        response = get_claude_response(prompt)
        write_response_to_ouput_file(response, output_filename)
        print(f"  Done: {output_filename}")
    
    print(f"\nCompleted processing Sections {start_num}-{end_num}")

if __name__ == "__main__":
    # local batch processing only
    if len(sys.argv) == 1:
        process_section_range(1, 2)  # Default: process sections 1-2
    
    elif len(sys.argv) == 2:
        input = sys.argv[1]
        filestem = Path(input)
        output_filename = 'bedrock_outputs/' + str(filestem.stem) + '.tex'
        prompt = construct_claude_prompt(str(input))
        response = get_claude_response(prompt)
        write_response_to_ouput_file(response, output_filename)
    
    elif len(sys.argv) == 3:
        # Allow range processing: python bedrock.py 1 57
        try:
            start_num = int(sys.argv[1])
            end_num = int(sys.argv[2])
            process_section_range(start_num, end_num)
        except ValueError:
            print("Error: Range arguments must be integers")
            print("Usage: python bedrock.py [start_num] [end_num]")
            print("   or: python bedrock.py <input_file_path>")
            sys.exit(1)
    
    else:
        print("Usage: python bedrock.py [start_num] [end_num]")
        print("   or: python bedrock.py <input_file_path>")
        sys.exit(1)
    


