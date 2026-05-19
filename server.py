import http.server
import socketserver
import urllib.parse
import subprocess
import json
import random
import base64
import io

PORT = 3000
APP_ID = "97081316098"
SCENE_ID = "scene-8Xudhpkf"

# Global lazy-loaded models
blip_processor = None
blip_model = None
chat_tokenizer = None
chat_model = None

def get_blip():
    global blip_processor, blip_model
    if blip_model is None:
        from transformers import BlipProcessor, BlipForConditionalGeneration
        import warnings
        warnings.filterwarnings("ignore")
        model_name = "Salesforce/blip-image-captioning-base"
        print("Loading BLIP model for image search...")
        blip_processor = BlipProcessor.from_pretrained(model_name)
        blip_model = BlipForConditionalGeneration.from_pretrained(model_name)
        print("BLIP model loaded!")
    return blip_processor, blip_model

def get_chat_model():
    global chat_tokenizer, chat_model
    if chat_model is None:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import warnings
        warnings.filterwarnings("ignore")
        model_name = "Qwen/Qwen1.5-0.5B-Chat"
        print("Loading local open-source LLM (Qwen) for chat...")
        chat_tokenizer = AutoTokenizer.from_pretrained(model_name)
        chat_model = AutoModelForCausalLM.from_pretrained(model_name)
        print("Chat model loaded!")
    return chat_tokenizer, chat_model

class APIHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        if parsed_path.path == '/api/search_image':
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data)
                img_data = data.get('image', '')
                if img_data.startswith('data:image'):
                    img_data = img_data.split(',')[1]
                img_bytes = base64.b64decode(img_data)
                
                from PIL import Image
                image = Image.open(io.BytesIO(img_bytes)).convert('RGB')
                
                # Get caption using BLIP
                processor, model = get_blip()
                inputs = processor(image, return_tensors="pt")
                out = model.generate(**inputs)
                caption = processor.decode(out[0], skip_special_tokens=True)
                
                print(f"Image caption generated: {caption}")
                
                # Search using the caption
                cmd = ["./vs", "search", "run", "--application-id", APP_ID, "--query", caption, "--page-size", "20"]
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                res_json = json.loads(result.stdout)
                res_json['caption'] = caption
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(res_json).encode('utf-8'))
                
            except Exception as e:
                print(f"Error processing image search: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
            return

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        
        if parsed_path.path == '/api/search':
            query_params = urllib.parse.parse_qs(parsed_path.query)
            q = query_params.get('q', [''])[0]
            if not q:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing query"}')
                return
            
            # Execute vs search
            cmd = ["./vs", "search", "run", "--application-id", APP_ID, "--query", q, "--page-size", "20"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(result.stdout.encode('utf-8'))
            return
            
        elif parsed_path.path == '/api/recommend':
            # Execute vs recommend
            cmd = ["./vs", "recommend", "run", "--application-id", APP_ID, "--scene-id", SCENE_ID, "--user-id", "test_user_123", "--page-size", "20"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # If recommend is empty, fallback to search with a random term to have some content in demo
            try:
                res_json = json.loads(result.stdout)
                if not res_json.get("result", {}).get("rec_results"):
                    fallback_terms = ["建筑", "人物", "风景", "跑车", "房间"]
                    term = random.choice(fallback_terms)
                    cmd_fallback = ["./vs", "search", "run", "--application-id", APP_ID, "--query", term, "--page-size", "20"]
                    result = subprocess.run(cmd_fallback, capture_output=True, text=True)
            except:
                pass

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(result.stdout.encode('utf-8'))
            return
            
        elif parsed_path.path == '/api/chat':
            query_params = urllib.parse.parse_qs(parsed_path.query)
            q = query_params.get('q', [''])[0]
            if not q:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing query"}')
                return
            
            content = ""
            related_items = []
            
            try:
                # 1. Use local Qwen model to generate chat response
                tokenizer, model = get_chat_model()
                messages = [
                    {"role": "system", "content": "你是一个非常有用的AI助手。你现在正在为一个素材平台服务。请用中文回答用户的提问，态度友好简明。"},
                    {"role": "user", "content": q}
                ]
                text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
                model_inputs = tokenizer([text], return_tensors="pt")
                generated_ids = model.generate(model_inputs.input_ids, max_new_tokens=150)
                generated_ids = [
                    output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
                ]
                content = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]
                
                # 2. Use ./vs search to get related items based on user's query
                cmd = ["./vs", "search", "run", "--application-id", APP_ID, "--query", q, "--page-size", "5"]
                result = subprocess.run(cmd, capture_output=True, text=True)
                res_json = json.loads(result.stdout)
                
                if "result" in res_json and "search_results" in res_json["result"]:
                    related_items = res_json["result"]["search_results"]
                    
            except Exception as e:
                print(f"Chat error: {e}")
                content = "抱歉，由于模型加载或系统异常，我暂时无法回答您的问题。"

            resp = {
                "content": content,
                "related_items": related_items
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return
            
        # For all other paths, serve static files (like index.html)
        return super().do_GET()

with socketserver.TCPServer(("", PORT), APIHandler) as httpd:
    print(f"Serving at port {PORT}")
    httpd.serve_forever()
