<!-- source: https://langtech-bsc.gitbook.io/aina-kit/llms-full.txt | retrieved: 2026-12-08 -->

> Agents can also search and read this documentation through its [MCP server](https://langtech-bsc.gitbook.io/aina-kit/~gitbook/mcp).

# Inici - Aina Kit

### Què és el Projecte Aina?

El **Projecte Aina** és una iniciativa estratègica impulsada per la Generalitat de Catalunya amb l'objectiu de fomentar i garantir un futur digital ple per a la llengua catalana. Se centra en el desenvolupament de tecnologies del llenguatge i intel·ligència artificial (IA) de codi obert i d'alta qualitat, específicament dissenyades i entrenades per al català i les seves variants. El projecte està desenvolupat pel Laboratori de Tecnologies del Llenguatge del Barcelona Supercomputing Center - Centre Nacional de Supercomputació (BSC-CNS).

La missió del Projecte Aina va més enllà de la simple creació d'eines; busca construir una infraestructura d'IA pública, oberta, transparent i responsable per al català. Això implica no només desenvolupar models i corpus lingüístics, sinó també assegurar que aquests recursos siguin accessibles per a empreses, administracions públiques, investigadors i la societat en general. Fent això, el projecte persegueix la sobirania digital de Catalunya, proporcionant alternatives robustes a les tecnologies d'IA comercials dominades per grans corporacions i garantint que el català tingui una presència sòlida i competitiva en l'ecosistema digital global.

### Què és l'Aina Kit?

L'**Aina Kit** és la materialització tangible del Projecte Aina. És una col·lecció completa i organitzada de models i conjunts de dades oberts desenvolupats pel projecte per a la comunitat. Funciona com un conjunt d'eines ("kit") perquè qualsevol persona o entitat interessada pugui construir productes i serveis basats en intel·ligència artificial en llengua catalana.

El contingut de l'Aina Kit és divers i abasta tot el cicle de vida del desenvolupament d'aplicacions d'IA:

* **Models de Llenguatge**: Inclou una àmplia gamma de models d'IA instruïts i fundacionals per a tasques de [text](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-text) (generació, classificació, etc.), [parla](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-parla) (reconeixement i síntesi de veu) i [traducció automàtica](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-traduccio-automatica).
* ***Datasets***** (Conjunts de Dades)**: Ofereix els corpus de [text](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-i-eines-per-a-models-de-text), [veu](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-i-eines-per-a-models-de-veu) i [traducció automàtica](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-per-a-la-traduccio-automatica), tant generals com especialitzats, que s'han utilitzat per entrenar i avaluar els models.
* **Eines d'Integració**: Proporciona eines per facilitar la integració d'aquests recursos en aplicacions i fluxos de treball existents.
* **Guia d'Adopció (FAQ)**: La [guia d'adopció (FAQ)](https://langtech-bsc.gitbook.io/aina-kit/integracio/adopcio-faq) recull de manera estructurada tota la informació essencial per entendre i aprofitar els recursos de l'Aina Kit: quines famílies de models hi ha, com es poden utilitzar (instruïts, fundacionals, per a NER, RAG, etc.), com desplegar-los i adaptar-los a cada cas d’ús. També inclou informació sobre llicències, requisits tècnics i eines de suport.
* **Demostradors**: Els [demostradors](https://langtech-bsc.gitbook.io/aina-kit/demostradors/a-spaces-de-hugging-face) mostren exemples pràctics i aplicacions dels models en funcionament, que serveixen d'inspiració i punt de partida.

Els models i els *datasets* (conjunts de dades) creats en el marc del Projecte Aina estan a disposició de totes aquelles entitats públiques i privades que els vulguin fer servir. Els recursos es publiquen en obert i amb llicències permissives.

Aquest és un document viu, que anirà evolucionant. Si ens vols fer arribar comentaris, correccions i/o sugerències de millora pots fer-ho via [el formulari de contacte](https://form.typeform.com/to/KcjhThot).

### Per estar al dia del Projecte Aina

El Projecte Aina es troba en constant evolució. Per a tots aquells interessats a seguir de prop el seu desenvolupament, resoldre dubtes o fins i tot col·laborar-hi activament, existeixen diverses plataformes i canals de comunicació.

* Com a primer recurs, aquesta mateixa pàgina de l’Aina Kit, amb les descripcions dels recursos.
* Si no es troba la resposta, consulta la [guia d’adopció (FAQ)](https://langtech-bsc.gitbook.io/aina-kit/integracio/adopcio-faq), que conté respostes a les preguntes més freqüents, breus tutorials i vídeos específics.
* Un tercer nivell es farà col·lectivament amb un [canal Discord](https://discord.gg/twy3GnBCaY) en què es pot compartir dubtes i solucions. Si hi ha preguntes més específiques, hi ha canals específics de models de Text, Veu, Traducció i Datasets on tant la comunitat com els investigadors del BSC podran resoldre els dubtes.

 A continuació, estan disponibles els enllaços oficials per no perdre cap novetat i formar part d'aquesta comunitat:

🌐 **Web i butlletí del projecte**

* [Web Projecte Aina](https://www.projecteaina.cat/)

🕸️ **Xarxes socials**

* [Discord](https://discord.gg/twy3GnBCaY)
* [@projecte\_aina](https://twitter.com/projecte_aina) a Twitter / X
* [Projecte Aina](https://www.linkedin.com/company/projecte-aina/) a LinkedIn

👥 **Espais de treball col·laboratiu i repositoris**

* Hugging Face - [Projecte Aina](https://huggingface.co/projecte-aina)
* GitHub - [Projecte Aina](https://github.com/projecte-aina)
* Common Voice - [Common Voice català](https://commonvoice.mozilla.org/ca/datasets)
* Zenodo - [Recursos de text en català](https://zenodo.org/communities/catalan-ai)

# General info

[Aina Hack website](https://cidai.eu/ainahack/)

[Aina Kit website](https://langtech-bsc.gitbook.io/aina-kit)

[Discord support timetable](https://docs.google.com/spreadsheets/d/1qaIIv2pTSPyuwY-Ns01iRLbBeOFYs6xUyHNvGfTYjcg/edit?gid=0#gid=0)

# Large Language Models

### Salamandra7b-Instruct

* Model: [BSC-LT/salamandra-7b-instruct](https://huggingface.co/BSC-LT/salamandra-7b-instruct)
* Inference:
* GPU: A100

### Salamandra2b-Instruct

* Model: [BSC-LT/salamandra-2b-instruct](https://huggingface.co/BSC-LT/salamandra-2b-instruct)
* Inference:
* GPU: A10

### Salamandra2b-Instruct-Aina-hack (Recomended)

**This is the new version of salamandra. (It is based on the same foundation model but is tuned to better**** ****follow the system prompt)**

* Model: [BSC-LT/salamandra-2b-instruct-aina-hack](https://huggingface.co/BSC-LT/salamandra-2b-instruct-aina-hack)
* Inference:
* GPU: A10

### Salamandra7b-Instruct-Aina-hack (Recomended)

**This is the new version of salamandra. (It is based on the same foundation model but is tuned to better follow the system prompt).**

* Model: [BSC-LT/salamandra-7b-instruct-aina-hack](https://huggingface.co/BSC-LT/salamandra-7b-instruct-aina-hack)
* Inference:
* GPU: A100

### Code examples

OpenAI Chat Completions

```python
#pip install openai
from dotenv import load_dotenv
import os
from openai import OpenAI
load_dotenv(".env")

HF_TOKEN = os.environ["HF_TOKEN"]
BASE_URL = os.environ["BASE_URL"]

#pip install openai
client = OpenAI(
       base_url=BASE_URL + "/v1/",
       api_key=HF_TOKEN
   )
messages = [{ "role": "system", "content": "you are a helpful assistant"}]
messages.append( {"role":"user", "content": "Tell me somthing about AI"})
stream = False
chat_completion = client.chat.completions.create(
   model="tgi",
   messages=messages,
   stream=stream,
   max_tokens=1000,
   # temperature=0.1,
   # top_p=0.95,
   # frequency_penalty=0.2,
)
text = ""
if stream:
 for message in chat_completion:
   text += message.choices[0].delta.content
   print(message.choices[0].delta.content, end="")
 print(text)
else:
 text = chat_completion.choices[0].message.content
 print(text)
```

Generate with requests

```python
import requests
HF_TOKEN = os.environ["HF_TOKEN"]
BASE_URL = os.environ["BASE_URL"]
model_name = "BSC-LT/salamandra-7b-instruct-aina-hack"
tokenizer = AutoTokenizer.from_pretrained(model_name)

headers = {
    "Accept" : "application/json",
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json"
}
system_prompt = "you are a helpful assistant"
text = "Tell me somthing about AI"
message = [ { "role": "system", "content": system_prompt} ]
message += [ { "role": "user", "content": text } ]
prompt = tokenizer.apply_chat_template(
   message,
   tokenize=False,
   add_generation_prompt=True,
)

payload = {
   "inputs": prompt,
   "parameters": {}
}
api_url = BASE_URL + "/generate"
response = requests.post(api_url, headers=headers, json=payload)
print(response.json())
```

Curl Chat Completions

```bash
URL=replace_with_endpoint_hf_url
TOKEN=replace_with_provided_token
curl "${URL}/v1/chat/completions" -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{
	"model": "tgi",
	"messages": [
    	{
        	"role": "user",
        	"content": "What is deep learning?"
    	}
	],
	"max_tokens": 150,
	"stream": true
}'
```

Curl Generate

```bash
URL=replace_with_endpoint_hf_url
TOKEN=replace_with_provided_token
curl "${URL}/generate" -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: appli
cation/json" -d '{
	"model": "tgi",
	"inputs": "what is AI",
	"max_tokens": 150,
	"stream": false
}'
```

### How to fine tune a model

You can follow this example from Meta, just pointing to the Salamandra models instead of Llama:

# Machine Translation Model

### BSC-LT/salamandraTA-2B

* Model: [BSC-LT/salamandraTA-2B](https://huggingface.co/BSC-LT/salamandraTA-2B)
* Inference:
* GPU: A10

### Code examples

OpenAI Chat Completion

#pip install openai python-dotenv

from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv(".env")
HF_TOKEN = os.environ["HF_TOKEN"]
BASE_URL = os.environ["BASE_URL"]

client = OpenAI(
       base_url=BASE_URL + "/v1/",
       api_key=HF_TOKEN
   )

src_lang_code = 'Spanish'
tgt_lang_code = 'Catalan'
sentence = 'Ayer se fue, tomó sus cosas y se puso a navegar.'
prompt = f'[{src_lang_code}] {sentence} \n[{tgt_lang_code}]'
stream = False
chat_completion = client.completions.create(
   model="tgi",
   prompt=prompt,
   stream=stream,
   max_tokens=1000,
   temperature=0.1, #Ajust this to fit to your needs
   # top_p=0.95,
   # frequency_penalty=0.2,
)
text = ""
if stream:
 for message in chat_completion:
   text += message.choices[0].text
   print(message.choices[0].text, end="")
 print(text)
else:
 text = chat_completion.choices[0].text
 print(text)

Generate with requests

```python
# pip install torch transformers python-dotenv requests
from dotenv import load_dotenv
import requests
from transformers import AutoTokenizer, AutoModelForCausalLM
import os

load_dotenv(".env")
HF_TOKEN = os.environ["HF_TOKEN"]
BASE_URL = os.environ["BASE_URL"]

src_lang_code = 'Spanish'
tgt_lang_code = 'Catalan'
sentence = 'Ayer se fue, tomó sus cosas y se puso a navegar.'
headers = {
    "Accept" : "application/json",
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json"
}
prompt = f'[{src_lang_code}] {sentence} \n[{tgt_lang_code}]'
payload = { "inputs": prompt, "parameters": {}}
response = requests.post(BASE_URL + "/generate", headers=headers, json=payload)
print(response.json()["generated_text"])
```

# Text To Speech

### Matxa TTS Cat Multispeaker

* Model: [projecte-aina/matxa-tts-cat-multispeaker](https://huggingface.co/projecte-aina/matxa-tts-cat-multispeaker)
* Inference:
* CPU: 2GB

### Matxa TTS Cat Multiaccent

* Model: [projecte-aina/matxa-tts-cat-multiaccent](https://huggingface.co/projecte-aina/matxa-tts-cat-multiaccent)
* Inference:
* CPU: 2GB

### alVoCat

* Model: [projecte-aina/alvocat-vocos-22khz](https://huggingface.co/projecte-aina/alvocat-vocos-22khz)
* Inference: None

TTS-APIs

[Matxa Multispeaker Catalan Central Endpoint](https://langtech-bsc.gitbook.io/aina-kit/aina-hack/text-to-speech/matxa-multispeaker-catalan-central-endpoint)

[Matxa Multiaccent Endpoint](https://langtech-bsc.gitbook.io/aina-kit/aina-hack/text-to-speech/matxa-multiaccent-endpoint)

# Matxa Multispeaker Catalan Central Endpoint

**Input parameters**

| Parameter     | Description                                                                                         | Type   | Options/Range                   | Recommended Values |
| ------------- | --------------------------------------------------------------------------------------------------- | ------ | ------------------------------- | ------------------ |
| text          | Input text to be converted to speech                                                                | string | Any text input                  | N/A                |
| voice         | Speaker ID for voice output                                                                         | int    | 47 different speakers available | N/A                |
| temperature   | Controls sampling variance during inference. Lower values yield higher quality but less variability | float  | 0.2 to 0.67                     | 0.2 to 0.67        |
| length\_scale | Related to speech speed. Higher values make the speech slower, while lower values make it faster    | float  | 0.75 to 0.9                     | 0.75 to 0.9        |

Each integer value is associated with one of the speakers you see in the list below. All names starting with “caf\_XXXXX” (female) and “cam\_XXXXX” (male) belong to speakers in the [OpenSLR69](https://huggingface.co/datasets/projecte-aina/openslr-slr69-ca-trimmed-denoised) dataset and short Catalan names in the [festcat](https://huggingface.co/datasets/projecte-aina/festcat_trimmed_denoisedfestcat) dataset.

```json
"cam_03115": 0,
  "caf_04247": 1,
  "caf_05450": 2,
  "cam_08935": 3,
  "caf_09901": 4,
  "ona": 5,
  "pol": 6,
  "cam_02689": 7,
  "caf_06042": 8,
  "jan": 9,
  "caf_08106": 10,
  "cam_04910": 11,
  "cam_08664": 12,
  "caf_07803": 13,
  "cam_06582": 14,
  "caf_06311": 15,
  "caf_07245": 16,
  "cam_06279": 17,
  "caf_09598": 18,
  "caf_09796": 19,
  "eva": 20,
  "cam_00762": 21,
  "caf_09204": 22,
  "caf_03944": 23,
  "caf_05147": 24,
  "uri": 25,
  "mar": 26,
  "cam_00459": 27,
  "teo": 28,
  "caf_03655": 29,
  "bet": 30,
  "cam_06705": 31,
  "caf_05739": 32,
  "caf_06008": 33,
  "cam_04484": 34,
  "cam_03386": 35,
  "cam_08967": 36,
  "caf_06942": 37,
  "cam_07140": 38,
  "pau": 39,
  "caf_08001": 40,
  "pep": 41,
  "cam_04787": 42,
  "eli": 43,
  "caf_01591": 44,
  "caf_02452": 45,
  "cam_02992": 46
```

### Code examples

**Python**

```python
import requests

API_URL = "https://x6g02u4lkf25gcjo.us-east-1.aws.endpoints.huggingface.cloud/api/tts"
headers = {
   "Authorization": "Bearer ",
}

def query(text):
   data = {"text": text, "voice": 20}
   return requests.post(API_URL, headers=headers, json=data)

response = query("Bon dia")
with open("output.wav", "wb") as f:
   f.write(response.content)
```

**Curl**

Please take into account the apostrophes. An effective way is to create a temporary JSON file to pass text and input parameters for inference.

```bash
printf '%s' '{
  "text": "L'\''Aina ha preparat aquest model de síntesi de veu.",
  "voice": 39,
  "type": "text"
}' > data.json

curl -X POST https://x6g02u4lkf25gcjo.us-east-1.aws.endpoints.huggingface.cloud/api/tts -H "Content-Type: application/json" -H "Authorization: Bearer " -d @data.json | play -t wav -

rm data.json// Some code
```

**Javascript**

Executed with Node.js. Install NPM (Node Package Manager) and with NPM install fetch-node library.

```javascript
const fetch = require("node-fetch");
const fs = require("fs");

// Define the API URL and headers
const API_URL = "https://x6g02u4lkf25gcjo.us-east-1.aws.endpoints.huggingface.cloud/api/tts";
const headers = {
    "Authorization": "Bearer ",
    "Content-Type": "application/json"
};

// Function to send the request
async function query(text) {
    const data = {
        text: text,
        voice: 20,
    };

    try {
        // POST request
        const response = await fetch(API_URL, {
            method: "POST",
            headers: headers,
            body: JSON.stringify(data)
        });

        // Check the response
        if (!response.ok) {
            throw new Error(`Error: ${response.status} ${response.statusText}`);
        }

        // Convert the response to a buffer
        const buffer = await response.buffer();

        // Write the buffer to an output file
        fs.writeFile("output.wav", buffer, (err) => {
            if (err) {
                console.error("Error saving the file:", err);
            } else {
                console.log("File saved as output.wav");
            }
        });

    } catch (error) {
        console.error("Error making request:", error);
    }
}

// Example usage
query("Bon dia.");

```

# Matxa Multiaccent Endpoint

### Input parameters

| Parameter     | Description                                                                                         | Type   | Options/Range                              | Recommended Values |
| ------------- | --------------------------------------------------------------------------------------------------- | ------ | ------------------------------------------ | ------------------ |
| text          | Input text to be converted to speech                                                                | string | Any text input                             | N/A                |
| voice         | Speaker name for voice output                                                                       | string | 8 speakers available                       | N/A                |
| accent        | Selected dialect for voice output                                                                   | string | balear, central, nord-occidental, valencia | N/A                |
| temperature   | Controls sampling variance during inference. Lower values yield higher quality but less variability | float  | 0.2 to 0.67                                | 0.2 to 0.67        |
| length\_scale | Related to speech speed. Higher values make the speech slower, while lower values make it faster    | float  | 0.75 to 0.9                                | 0.75 to 0.9        |

List of associated accents and speakers (female voice and male voice) available. Each integer value is associated with one of the speakers you see in the list below:

| Accent          | Name | speaker\_id |
| --------------- | ---- | ----------- |
| Balear          | Quim | 0           |
| Balear          | Olga | 1           |
| Central         | Grau | 2           |
| Central         | Elia | 3           |
| Nord-occidental | Pere | 4           |
| Nord-occidental | Emma | 5           |
| Valencia        | Lluc | 6           |
| Valencia        | Gina | 7           |

### Code examples

Python

```python
import requests

API_URL = "https://p1b28cv1e843tih1.eu-west-1.aws.endpoints.huggingface.cloud/api/tts"
headers = {
   "Authorization": "Bearer ",
}

def query(text):
   data = {"text": text, "voice": "quim", "accent": "balear"}
   return requests.post(API_URL, headers=headers, json=data)

response = query("Bon dia")
with open("output.wav", "wb") as f:
   f.write(response.content)
```

**Curl**

One effective way is to create a temporary JSON archive to pass text and input parameters for inference.

```bash
printf '%s' '{
  "text": "Ara caldrà veure què passa amb aquestes investigacions judicials, si segueixen endavant i se l'\''acaba jutjant, o si es desestimen d'\''acord amb la immunitat que tindrà un altre cop com a president del país.",
  "voice": “quim”,
  “accent”: “balear”,
  "type": "text"
}' > data.json

curl -X POST https://p1b28cv1e843tih1.eu-west-1.aws.endpoints.huggingface.cloud/api/tts -H "Content-Type: application/json" -H "Authorization: Bearer "  -d @data.json | play -t wav -
```

**Javascript (Nodejs)**

Executed with Nodejs. Install NPM (Node Package Manager) and with NPM install fetch-node library.

```javascript
const fetch = require("node-fetch");
const fs = require("fs");

// Define the API URL and headers
const API_URL = "https://p1b28cv1e843tih1.eu-west-1.aws.endpoints.huggingface.cloud/api/tts";
const headers = {
    "Authorization": "Bearer ",
    "Content-Type": "application/json"
};

// Function to send the request
async function query(text) {
    const data = {
        text: text,
        accent: “balear”,
        voice: “olga”
    };

    try {
        // POST request
        const response = await fetch(API_URL, {
            method: "POST",
            headers: headers,
            body: JSON.stringify(data)
        });

        // Check the response
        if (!response.ok) {
            throw new Error(`Error: ${response.status} ${response.statusText}`);
        }

        // Convert the response to a buffer
        const buffer = await response.buffer();

        // Write the buffer to an output file
        fs.writeFile("output.wav", buffer, (err) => {
            if (err) {
                console.error("Error saving the file:", err);
            } else {
                console.log("File saved as output.wav");
            }
        });

    } catch (error) {
        console.error("Error making request:", error);
    }
}

// Your query
query("Bon dia.");

```

# Automatic Speech Recognition

### faster-whisper-large-v3-ca-3catparla

* Model: [projecte-aina/faster-whisper-large-v3-ca-3catparla](https://huggingface.co/projecte-aina/faster-whisper-large-v3-ca-3catparla)
* Inference:
* GPU: T4
* How to use it: [Notebook for using Faster Whisper](https://colab.research.google.com/drive/1v_3m1aR9CwYXgPVBlhwDI9Hz4V5Dlh95?usp=sharing)

### STT Ca Citrinet 512

* Model: [projecte-aina/stt-ca-citrinet-512](https://huggingface.co/projecte-aina/stt-ca-citrinet-512)
* Inference:
* GPU: T4

### whisper-large-v3-ca-3catparla

* Model: [whisper-large-v3-ca-3cat parla](https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla)
* Inference:
* GPU: T4

**ASR APIs**

* How to use it: [Notebook for using whisper ](https://colab.research.google.com/drive/1MHiPrffNTwiyWeUyMQvSdSbfkef_8aJC?usp=sharing)

**whisper-large-v3-ca-3catparla endpoint**

```python
import requests

API_URL = "https://ddb95svxi9vs16zy.us-east-1.aws.endpoints.huggingface.cloud"
headers = {
   "Accept": "application/json",
   "Authorization": "Bearer ",
   "Content-Type": "audio/wav",
}

def query(filename):
   with open(filename, "rb") as f:
       data = f.read()
   response = requests.post(API_URL, headers=headers, data=data)
   return response.json()

output = query("sample1.wav")
```

#### faster-whisper endpoint

Python

```python
import requests
API_URL = "https://l9w4uzm374uyn9xk.us-east-1.aws.endpoints.huggingface.cloud"
headers = {
  "Accept": "application/json",
  "Authorization": "Bearer HF_token",
  "Content-Type": "audio/wav",
}
def query(filename):
  with open(filename, "rb") as f:
      data = f.read()
  response = requests.post(API_URL, headers=headers, data=data)
  return response.json()
output = query("sample1.wav")
```

Curl

```bash
curl "https://l9w4uzm374uyn9xk.us-east-1.aws.endpoints.huggingface.cloud/" \
-X POST \
--data-binary '@sample1.flac' \
-H "Accept: application/json" \
-H "Authorization: Bearer hf_XXXXX" \
-H "Content-Type: audio/flac" \// Some code
```

**Citrinet endpoint**

Python

```python
import requests

API_URL = "https://h3xisjmpemyv68l1.us-east-1.aws.endpoints.huggingface.cloud/"
headers = {
   "Accept" : "application/json",
   "Authorization": "Bearer hf_xxxx",
   "Content-Type": "audio/wav"
}

def query(filename):
   with open(filename, "rb") as f:
       data = f.read()
   response = requests.post(API_URL, headers=headers, data=data)
   return response.json()

output = query("sample.wav")
print(output)
```

Possible issues with endpoints:

*HTTP/1.1 401 Unauthorized:* The Hugging Face token was not specified, or the token is invalid. Copy the token code and replace it where \ in the headers

 *HTTP/1.1 503:* The service is unavailable. Occurs when the endpoint is initializing, as it is not active all the time. Try the same request again.

# Models de text

### Models llestos per utilitzar (instruïts)
Descripció / Funció | LLM instruït - Function Calling (multilingüe) | Nom model | ALIA-40b-fc-2606 | Model card | https://huggingface.co/BSC-LT/ALIA-40b-fc-2606 (https://huggingface.co/BSC-LT/ALIA-40b-fc-2606) | Comentaris | Versió de la família ALIA especialitzada en function calling i tasques agèntiques. Aquesta versió incorpora capacitats explícites de raonament, una plantilla de xat actualitzada per millorar la fiabilitat en la crida a funcions i un conjunt d’entrenament més ampli i depurat. Destaca especialment per la seva millora en tasques complexes de diversos passos i per un rendiment agèntic significativament superior respecte de la versió anterior. |
Descripció / Funció | LLM instruït - Function Calling (multilingüe) | Nom model | ALIA-40b-fc-2606-GGUF | Model card | https://huggingface.co/BSC-LT/ALIA-40b-fc-2606-GGUF (https://huggingface.co/BSC-LT/ALIA-40b-fc-2606-GGUF) | Comentaris | Versió quantitzada GGUF del model ALIA-40b-fc-2606. |
Descripció / Funció | LLM instruït (multilingüe) | Nom model | ALIA-40b-instruct-2606 | Model card | https://huggingface.co/BSC-LT/ALIA-40b-instruct-2606 (https://huggingface.co/BSC-LT/ALIA-40b-instruct-2606) | Comentaris | Última versió de la família de models ALIA. Aquesta versió incorpora millores en el seguiment d’instruccions i la robustesa davant d’entrades sorolloses o ambigües, juntament amb una alineació de seguretat reforçada. Destaca, a més, per una major coherència i comprensió contextual en converses de múltiples torns, un millor seguiment de les instruccions definides en el system prompt i capacitats ampliades per treballar amb contextos llargs. |
Descripció / Funció | LLM instruït (multilingüe) | Nom model | ALIA-40b-instruct-2606-GGUF | Model card | https://huggingface.co/BSC-LT/ALIA-40b-instruct-2601-GGUF (https://huggingface.co/BSC-LT/ALIA-40b-instruct-2601-GGUF) | Comentaris | Versió quantitzada GGUF del model ALIA-40b-instruct-2606 |
Descripció / Funció | LLM instruït (anglès, castellà, català) | Nom model | salamandra-7b-instruct-2606 | Model card | https://huggingface.co/BSC-LT/salamandra-7b-instruct-2606 (https://huggingface.co/BSC-LT/salamandra-7b-instruct-2606) | Comentaris | Última versió de la família de models Salamandra-7B. Aquesta versió incorpora millores en el seguiment d’instruccions i una major robustesa davant d’entrades sorolloses, ambigües o mal formulades, juntament amb una alineació de seguretat reforçada. Destaca, a més, per una major coherència i comprensió contextual en converses de múltiples torns, un millor seguiment del system prompt i capacitats ampliades per treballar amb contextos llargs. |
Descripció / Funció | LLM instruït (anglès, castellà, català) | Nom model | salamandra-2b-instruct | Model card | https://huggingface.co/BSC-LT/salamandra-2b-instruct (https://huggingface.co/BSC-LT/salamandra-2b-instruct) | Comentaris | Model salamandra-2b entrenat amb 276.000 instruccions en anglès, castellà i català, recollides de diversos corpus oberts. |

### Models per a desenvolupadors (fundacionals i per a fine-tuning)

Descripció / Funció | Nom model | Model card | Comentaris |
LLM (multilingüe) | ALIA-40b | https://huggingface.co/BSC-LT/ALIA-40b (https://huggingface.co/BSC-LT/ALIA-40b) | Model generatiu multilingüe, entrenat des de zero en 35 idiomes europeus, amb 40.000 milions de paràmetres i 9,37 bilions de tokens. |
LLM (multilingüe) | salamandra-7b | https://huggingface.co/BSC-LT/salamandra-7b (https://huggingface.co/BSC-LT/salamandra-7b) | Model generatiu multilingüe entrenat des de zero en 35 llengües europees, amb 7.000 milions de paràmetres i 12,875 bilions de tokens. |
LLM (multilingüe) | salamandra-2b | https://huggingface.co/BSC-LT/salamandra-2b (https://huggingface.co/BSC-LT/salamandra-2b) | Model generatiu multilingüe, entrenat des de zero en 35 llengües europees, amb 2.000 milions de paràmetres i 12,875 bilions de tokens. |
Model transformer (català–anglès) | MrBERT-ca | https://huggingface.co/BSC-LT/MrBERT-ca (https://huggingface.co/BSC-LT/MrBERT-ca) | Model bilingüe català–anglès basat en ModernBERT (https://huggingface.co/answerdotai/ModernBERT-base/tree/main) i derivat de MrBERT-es (https://huggingface.co/BSC-LT/MrBERT-es)  mitjançant una adaptació de vocabulari i ajust dels embeddings. Posteriorment, es continua el seu preentrenament amb 47.400 milions de tokens equilibrats entre ambdues llengües. |
Model transformer (català) | RoBERTa-ca | https://huggingface.co/BSC-LT/RoBERTa-ca (https://huggingface.co/BSC-LT/RoBERTa-ca) | Model per al català basat en RoBERTa (https://huggingface.co/FacebookAI/roberta-base), amb pesos inicialitzats des de mRoBERTa (https://huggingface.co/BSC-LT/mRoBERTa) i ajustaments als embeddings per a diferències de tokenització. Preentrenat de manera contínua amb 95 GB de dades en català d'alta qualitat. |
Model transformer (català) | DistilRoBERTa-base-ca-v2 | https://huggingface.co/projecte-aina/distilroberta-base-ca-v2 (https://huggingface.co/projecte-aina/distilroberta-base-ca-v2) | Versió destil·lada del model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2). Això fa que el model sigui més lleuger i ràpid que l'original, a costa d'un rendiment lleugerament inferior. |
Model longformer (català) | longformer-base-4096-ca-v2 | https://huggingface.co/projecte-aina/longformer-base-4096-ca-v2 (https://huggingface.co/projecte-aina/longformer-base-4096-ca-v2) | Versió longformer del model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) que permet processar contextos de fins a 4096 tokens. |
Model transformer (català) | RoBERTa-base-ca-v2 | https://huggingface.co/projecte-aina/roberta-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) | Model basat en el model RoBERTa base (https://github.com/facebookresearch/fairseq/tree/main/examples/roberta) i entrenat amb la segona versió del corpus textual català. |
Model transformer (català) | RoBERTa-large-ca-v2 | https://huggingface.co/projecte-aina/roberta-large-ca-v2 (https://huggingface.co/projecte-aina/roberta-large-ca-v2) | Model basat en el model RoBERTa large (https://github.com/facebookresearch/fairseq/tree/main/examples/roberta) i entrenat amb la segona versió del corpus textual català. |
Model sentence-transformer (català) | ST-NLI-ca | https://huggingface.co/projecte-aina/ST-NLI-ca_paraphrase-multilingual-mpnet-base (https://huggingface.co/projecte-aina/ST-NLI-ca_paraphrase-multilingual-mpnet-base) | Model sentence-transformer desenvolupat a partir del model multilingüe parafrase-multilingual-mpnet-base-v2 (https://huggingface.co/sentence-transformers/paraphrase-multilingual-mpnet-base-v2) utilitzant dos conjunts de dades de NLI en català: TE-ca (https://huggingface.co/datasets/projecte-aina/teca) i XNLI-ca (https://huggingface.co/datasets/projecte-aina/xnli-ca). Aquest model mapeja frases i paràgrafs a un espai vectorial de 768 dimensions i es pot utilitzar per a tasques com clustering o cerca semàntica. |

### Adaptació de models a tasques específiques

Descripció / Funció | Nom model | Model card | Comentaris |
Moderació de continguts | Salamandra-7b-instruct-guard | https://huggingface.co/BSC-LT/salamandra-7b-instruct-guard (https://huggingface.co/BSC-LT/salamandra-7b-instruct-guard) | Model de classificació de seguretat dissenyat per a la moderació de contingut en català, castellà i anglès. Està construït sobre Salamandra-7b-Instruct (https://huggingface.co/BSC-LT/salamandra-7b-instruct).  |
Pregunta-Resposta en un entorn RAG | Salamandra 7B aligned EADOP | https://huggingface.co/projecte-aina/salamandra-7b-aligned-EADOP (https://huggingface.co/projecte-aina/salamandra-7b-aligned-EADOP) | Prova de concepte per demostrar com l'ajustament amb dades dins i fora del domini millora un xatbot RAG específic, assegurant respostes adequades dins del seu àmbit i evitant respostes fora de context. El model s'ha adaptat al conjunt de dades alinia/EADOP-RAG-out-of-domain  (https://huggingface.co/datasets/alinia/EADOP-RAG-out-of-domain)amb més de 2.000 missatges recollits en col·laboració amb l'Entitat Autònoma del Diari Oficial i de Publicacions. (https://dogc.gencat.cat/ca/sobre-el-dogc/eadop/) |
Reconeixement d’entitats (NER) | DEBERTA_CIEL | https://huggingface.co/projecte-aina/DEBERTA_CIEL (https://huggingface.co/projecte-aina/DEBERTA_CIEL) | Model de reconeixement d'entitats multilingües (castellà, català i anglès) basat en el model deberta-v3-large (https://huggingface.co/microsoft/deberta-v3-base) i adaptat amb el conjunt de dades CEIL (https://huggingface.co/datasets/projecte-aina/ceil). |
Reconeixement d’entitats (NER) | multiner_ceil | https://huggingface.co/projecte-aina/multiner_ceil (https://huggingface.co/projecte-aina/multiner_ceil) | Model de reconeixement d'entitats en català basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades CEIL (https://huggingface.co/datasets/projecte-aina/ceil). |
Reconeixement d’entitats (NER) | roberta-base-ca-v2-cased-ner | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-ner (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-ner) | Model de reconeixement d'entitats en català basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades AnCora-Ca-NER (https://huggingface.co/datasets/projecte-aina/ancora-ca-ner). |
Classificació textual | roberta-base-ca-v2-cawikitc | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cawikitc (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cawikitc) | Model de classificació textual zero-shot en català basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades de classificació CaWikiTC (https://huggingface.co/datasets/projecte-aina/CaWikiTC) reformulat com a implicació. |
Classificació textual | roberta-base-ca-v2-cased-tc | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-tc (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-tc) | Model de classificació textual basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades TeCla (https://huggingface.co/datasets/projecte-aina/tecla). |
Classificació textual | roberta-base-ca-v2-cased-wikicat-ca | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-wikicat-ca (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-wikicat-ca) | Model de classificació textual (seguint la classificació de la Viquipèdia) basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades WikiCAT_ca (https://huggingface.co/datasets/projecte-aina/WikiCAT_ca). |
Similitud textual semàntica | roberta-base-ca-v2-cased-sts | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-sts (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-sts) | Model de similitud textual semàntica basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades STS-ca (https://huggingface.co/datasets/projecte-aina/sts-ca). |
Annotació morfosintàctica (POS) | roberta-base-ca-v2-cased-pos | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-pos (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-pos) | Model d'anotació morfosintàctic basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades Ancora-ca-pos. |
Pregunta - resposta | roberta-base-ca-v2-cased-qa | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-qa (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-qa) | Model de pregunta- resposta basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades CatalanQA (https://huggingface.co/datasets/projecte-aina/catalanqa). |
Implicació textual | roberta-base-ca-v2-cased-te | https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-te (https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-te) | Model d'implicació textual basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb el conjunt de dades TE-ca (https://huggingface.co/datasets/projecte-aina/teca). |
Paràfrasi | roberta-large-ca-paraphrase | https://huggingface.co/projecte-aina/roberta-large-ca-paraphrase (https://huggingface.co/projecte-aina/roberta-large-ca-paraphrase) | Model de paràfrasi basat en el model RoBERTa-large-ca-v2 (https://huggingface.co/projecte-aina/roberta-large-ca-v2) i adaptat amb el conjunt de dades Parafraseja (https://huggingface.co/datasets/projecte-aina/Parafraseja). |
Classificació d’intents | roberta-base-ca-v2-massive | https://huggingface.co/projecte-aina/roberta-base-ca-v2-massive (https://huggingface.co/projecte-aina/roberta-base-ca-v2-massive) | Model de classificació d'intents basat en el model RoBERTa-base-ca-v2 (https://huggingface.co/projecte-aina/roberta-base-ca-v2) i adaptat amb les dades en català incloses al conjunt de dades MASSIVE 1.1 (https://huggingface.co/datasets/AmazonScience/massive). |
Classificació d’intents | roberta-large-ca-v2-massive | https://huggingface.co/projecte-aina/roberta-large-ca-v2-massive (https://huggingface.co/projecte-aina/roberta-large-ca-v2-massive) | Model de classificació d'intents basat en el model RoBERTa-large-ca-v2 (https://huggingface.co/projecte-aina/roberta-large-ca-v2) i adaptat amb el conjunt de dades MASSIVE 1.1 (https://huggingface.co/datasets/AmazonScience/massive). |

### Word Embeddings

Descripció / Funció | Nom model | Model card | Comentaris |
Word embeddings | Catalan CBOW Word Embeddings in Floret | https://zenodo.org/records/7330331 (https://zenodo.org/records/7330331) | Word embeddings Floret per al català, entrenats amb un corpus de més de 34 GB. |

# Models de parla

Descripció / Funció | Nom model | Model card | Comentaris |  |
Reconeixement de la parla | whisper-timestamped-cs | https://huggingface.co/BSC-LT/whisper-timestamped-cs (https://huggingface.co/BSC-LT/whisper-timestamped-cs) | Model acústic per al reconeixement automàtic de la parla en contextos d’alternança de parla entre el castellà i el català. És el resultat de l’afinament del model openai/whisper-large-v3 (https://huggingface.co/openai/whisper-large-v3) amb BSC-LT/CAESAR-TINY (https://huggingface.co/datasets/BSC-LT/CAESAR-TINY), un conjunt de dades de dues hores amb parla alternada en castellà i català. |  |
Reconeixement de la parla | ConMamba-small-ca | https://huggingface.co/BSC-LT/ConMamba-small-ca (https://huggingface.co/BSC-LT/ConMamba-small-ca) | Model acústic per al reconeixement automàtic de la parla en català, basat en l’arquitectura ConMamba, que combina models d’espai d’estats amb capes convolucionals per millorar l’eficiència i el rendiment en tasques d’ASR. El model ha estat entrenat amb un corpus de 4.929 hores. |  |
Síntesi de la parla (multiparlant) | matxa-tts-v2-ca-central-graphemes | https://huggingface.co/BSC-LT/matxa-tts-v2-ca-central-graphemes (https://huggingface.co/BSC-LT/matxa-tts-v2-ca-central-graphemes) | Model neuronal de text a veu (TTS) multiparlant en català que treballa amb grafemes. Funciona conjuntament amb un model de vocoder per generar veu expressiva i d’alta qualitat de manera eficient. Es pot utilitzar amb qualsevol vocoder, com ara 🥑 alVoCat (https://huggingface.co/projecte-aina/alvocat-vocos-22khz) o Wavenext (https://huggingface.co/BSC-LT/wavenext-mel). |  |
Reconeixement de la parla | whisper-large-v3-ca-punctuated-3370h | https://huggingface.co/BSC-LT/whisper-large-v3-ca-punctuated-3370h (https://huggingface.co/BSC-LT/whisper-large-v3-ca-punctuated-3370h) | Model per al reconeixement automàtic de la parla en català, optimitzat a partir del model whisper-large-v3 (https://huggingface.co/openai/whisper-large-v3) amb 4.700 hores d’enregistraments en català. Entrenat amb dades acuradament transcrites, que inclouen puntuació i majúscules, el model genera transcripcions estructurades i llegibles, superant els models estàndard de reconeixement de la parla. |  |
Reconeixement de la parla | faster-whisper-large-v3-ca-punctuated-3370h | https://huggingface.co/BSC-LT/faster-whisper-large-v3-ca-punctuated-3370h (https://huggingface.co/BSC-LT/faster-whisper-large-v3-ca-punctuated-3370h) | Model de reconeixement de la parla, resultat de convertir el model whisper-large-v3-ca-punctuated-3370 (https://huggingface.co/BSC-LT/whisper-large-v3-ca-punctuated-3370h) a un model més lleuger amb faster-whisper (https://github.com/SYSTRAN/faster-whisper/tree/master). |  |
Reconeixement de la parla | whisper-bsc-large-v3-cat | https://huggingface.co/BSC-LT/whisper-bsc-large-v3-cat (https://huggingface.co/BSC-LT/whisper-bsc-large-v3-cat) | Model per al reconeixement automàtic de la parla en català, optimitzat a partir del model whisper-large-v3 (https://huggingface.co/openai/whisper-large-v3) amb 4.700 hores d’enregistraments en català. El model està dissenyat per transcriure àudio en català a text pla, sense signes de puntuació. |  |
Reconeixement de la parla | faster-whisper-bsc-large-v3-cat | https://huggingface.co/BSC-LT/faster-whisper-bsc-large-v3-cat (https://huggingface.co/BSC-LT/faster-whisper-bsc-large-v3-cat) | Model de reconeixement de la parla, resultat de convertir el model whisper-bsc-large-v3-cat (https://huggingface.co/BSC-LT/whisper-bsc-large-v3-cat) a un model més lleuger amb faster-whisper (https://github.com/SYSTRAN/faster-whisper/tree/master). |  |
Reconeixement de la parla | hubert-base-ca-2k | https://huggingface.co/BSC-LT/hubert-base-ca-2k (https://huggingface.co/BSC-LT/hubert-base-ca-2k) | Model HuBERT Base  preentrenat amb 1.778 hores de registre de veu en català. Manté la mateixa arquitectura que el model hubert-base-ls960 (https://huggingface.co/facebook/hubert-base-ls960) original. |  |
Síntesi de la parla (multiparlant i multidialectal) | Matxa-TTS Catalan Multiaccent | https://huggingface.co/projecte-aina/matxa-tts-cat-multiaccent (https://huggingface.co/projecte-aina/matxa-tts-cat-multiaccent) | Model de síntesi de la parla multiparlant i multidialectal (balear, central, nord-occidental i valencià) entrenat amb el conjunt de dades LaFrescat (https://huggingface.co/datasets/projecte-aina/LaFrescat). |  |
Síntesi de la parla (multiparlant) | Matxa-TTS Catalan Multispeaker | https://huggingface.co/projecte-aina/matxa-tts-cat-multispeaker (https://huggingface.co/projecte-aina/matxa-tts-cat-multispeaker) | Model de síntesi de parla multiparlant entrenat amb els conjunts de dades Festcat (https://huggingface.co/datasets/projecte-aina/festcat_trimmed_denoised) i OpenSLR69 (https://huggingface.co/datasets/projecte-aina/openslr-slr69-ca-trimmed-denoised). |  |
Síntesi de la parla | alvocat-vocos-22khz | https://huggingface.co/projecte-aina/alvocat-vocos-22khz (https://huggingface.co/projecte-aina/alvocat-vocos-22khz) | Codificador de veu per a la síntesi de la parla en català a partir d'espectrogrames de mel basat en l'arquitectura Vocos entrenat amb els conjunts de dades Festcat (https://huggingface.co/datasets/projecte-aina/festcat_trimmed_denoised), OpenSLR69 (https://huggingface.co/datasets/projecte-aina/openslr-slr69-ca-trimmed-denoised) i  LaFrescat (https://huggingface.co/datasets/projecte-aina/LaFrescat). |  |
Reconeixement de la parla (bilingüe) | stt_ca-es_conformer_transducer_large | https://huggingface.co/projecte-aina/stt_ca-es_conformer_transducer_large (https://huggingface.co/projecte-aina/stt_ca-es_conformer_transducer_large) | Model de reconeixement de la parla derivat de NVIDIA/stt_es_conformer_transducer_large (https://huggingface.co/nvidia/stt_es_conformer_transducer_large) i ajustat amb un corpus bilingüe català-castellà de 7.426 hores d'àudio |  |
Reconeixement de la parla | whisper-large-v3-tiny-caesar | https://huggingface.co/projecte-aina/whisper-large-v3-tiny-caesar (https://huggingface.co/projecte-aina/whisper-large-v3-tiny-caesar) | Model de reconeixement de la parla derivat del model whisper-large-v3 (https://huggingface.co/openai/whisper-large-v3), optimitzat per al reconeixement automàtic de la parla en contextos de canvi de codi entre català i castellà. |  |
Reconeixement de la parla | whisper-large-v3-ca-3catparla | https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla (https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla) | Model de reconeixement de la parla ajustat a partir del model whisper-large-v3 (https://huggingface.co/openai/whisper-large-v3) amb 710 hores d'enregistraments. | https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla (https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla) |
Reconeixement de la parla | faster-whisper-large-v3-ca-3catparla | https://huggingface.co/projecte-aina/faster-whisper-large-v3-ca-3catparla (https://huggingface.co/projecte-aina/faster-whisper-large-v3-ca-3catparla) | Model de reconeixement de la parla, resultat de convertir el model whisper-large-v3-ca-3catparla (https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla) a un model més lleuger amb faster-whisper (https://github.com/SYSTRAN/faster-whisper/tree/master). |  |
Reconeixement de la parla | catalan-verification-model-pkt-a | https://huggingface.co/BSC-LT/catalan-verification-model-pkt-a (https://huggingface.co/BSC-LT/catalan-verification-model-pkt-a) | Model acústic basat en nvidia/parakeet-rnnt-1.1b (https://huggingface.co/nvidia/parakeet-rnnt-1.1b) i dissenyat per al reconeixement automàtic de la parla en català. Està pensat per utilitzar-se conjuntament amb el model catalan-verification-model-pkt-b (https://huggingface.co/BSC-LT/catalan-verification-model-pkt-b), amb l’objectiu de facilitar la verificació creuada i incrementar la fiabilitat de les transcripcions en contextos sense anotació o amb supervisió feble. |  |
Reconeixement de la parla | catalan-verification-model-pkt-b | https://huggingface.co/BSC-LT/catalan-verification-model-pkt-b (https://huggingface.co/BSC-LT/catalan-verification-model-pkt-b) | Model acústic basat en nvidia/parakeet-rnnt-1.1b (https://huggingface.co/nvidia/parakeet-rnnt-1.1b) i dissenyat per al reconeixement automàtic de la parla en català. Està pensat per utilitzar-se conjuntament amb el model catalan-verification-model-pkt-a (https://huggingface.co/BSC-LT/catalan-verification-model-pkt-a), amb l’objectiu de facilitar la verificació creuada i incrementar la fiabilitat de les transcripcions en contextos sense anotació o amb supervisió feble. |  |

# Models de traducció automàtica

Descripció / Funció | Nom model | Model card | Comentaris |
Traducció automàtica multilingüe | SalamandraTA-7b-instruct | https://huggingface.co/BSC-LT/salamandraTA-7b-instruct (https://huggingface.co/BSC-LT/salamandraTA-7b-instruct) | SalamandraTA-7b-instruct és el resultat d’un procés de preentrenament continu de Salamandra-7b amb dades paral·leles i tècniques d'instrucció. SalamandraTA-7b-instruct destaca per la seva competència en 35 llengües europees, a més de 3 varietats regionals. |
Traducció automàtica multilingüe | SalamandraTA-7b-instruct-GGUF | https://huggingface.co/BSC-LT/salamandraTA-7B-instruct-GGUF (https://huggingface.co/BSC-LT/salamandraTA-7B-instruct-GGUF) | Versió quantitzada GGUF del model  SalamandraTA-7b-instruct. |
Traducció automàtica multilingüe | SalamandraTA-2b-instruct | https://huggingface.co/BSC-LT/salamandraTA-2b-instruct (https://huggingface.co/BSC-LT/salamandraTA-2b-instruct) | SalamandraTA-2b-instruct és el resultat d’un procés de preentrenament continu de Salamandra-2b amb dades paral·leles i tècniques d'instrucció. SalamandraTA-7b-instruct destaca per la seva competència en 35 llengües europees, a més de 3 varietats regionals. |
Traducció automàtica multilingüe | SalamandraTA-7b-instruct-GGUF | https://huggingface.co/BSC-LT/salamandraTA-2B-instruct-GGUF (https://huggingface.co/BSC-LT/salamandraTA-2B-instruct-GGUF) | Versió quantitzada GGUF del model  SalamandraTA-2b-instruct. |
Català → Espanyol | aina-translator-ca-es | https://huggingface.co/projecte-aina/aina-translator-ca-es (https://huggingface.co/projecte-aina/aina-translator-ca-es) | Model de traducció català-espanyol entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt de 92 milions de parells de frases. |
Espanyol → Català | aina-translator-es-ca | https://huggingface.co/projecte-aina/aina-translator-es-ca (https://huggingface.co/projecte-aina/aina-translator-es-ca) | Model de traducció espanyol-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt de 92 milions de parells de frases. |
Català → Anglès | aina-translator-ca-en | https://huggingface.co/projecte-aina/aina-translator-ca-en (https://huggingface.co/projecte-aina/aina-translator-ca-en) | Model de traducció català-anglès entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt de 30.023.034 milions de parells de frases. |
Anglès → Català | aina-translator-en-ca | https://huggingface.co/projecte-aina/aina-translator-en-ca (https://huggingface.co/projecte-aina/aina-translator-en-ca) | Model de traducció anglès-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt de 30.023.034 milions de parells de frases. |
Català → Portuguès | aina-translator-ca-pt | https://huggingface.co/projecte-aina/aina-translator-ca-pt (https://huggingface.co/projecte-aina/aina-translator-ca-pt) | Model de traducció català-portuguès entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Portuguès → Català | aina-translator-pt-ca | https://huggingface.co/projecte-aina/aina-translator-pt-ca (https://huggingface.co/projecte-aina/aina-translator-pt-ca) | Model de traducció portuguès-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Català → Italià | aina-translator-ca-it | https://huggingface.co/projecte-aina/aina-translator-ca-it (https://huggingface.co/projecte-aina/aina-translator-ca-it) | Model de traducció català-italià entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Italià → Català | aina-translator-it-ca | https://huggingface.co/projecte-aina/aina-translator-it-ca (https://huggingface.co/projecte-aina/aina-translator-it-ca) | Model de traducció italià-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Català → Francès | aina-translator-ca-fr | https://huggingface.co/projecte-aina/aina-translator-ca-fr (https://huggingface.co/projecte-aina/aina-translator-ca-fr) | Model de traducció català-francès entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Francès → Català | aina-translator-fr-ca | https://huggingface.co/projecte-aina/aina-translator-fr-ca (https://huggingface.co/projecte-aina/aina-translator-fr-ca) | Model de traducció francès-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Català → Alemany | aina-translator-ca-de | https://huggingface.co/projecte-aina/aina-translator-ca-de (https://huggingface.co/projecte-aina/aina-translator-ca-de) | Model de traducció català-alemany entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Alemany → Català | aina-translator-de-ca | https://huggingface.co/projecte-aina/aina-translator-de-ca (https://huggingface.co/projecte-aina/aina-translator-de-ca) | Model de traducció alemany-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt d'aproximadament 100 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Projecte Aina’s Spanish-Catalan model (https://huggingface.co/projecte-aina/aina-translator-es-ca). |
Català → Xinès | aina-translator-ca-zh | https://huggingface.co/projecte-aina/aina-translator-ca-zh (https://huggingface.co/projecte-aina/aina-translator-ca-zh) | Model basat en el M2M100 1.2B, ajustat específicament per a la traducció entre català i xinès. Està entrenat amb una combinació de conjunts de dades català-xinès que sumen un total de 94.187.858 parells de frases. D’aquests, 113.305 parells de frases són dades paral·leles recollides del web, mentre que els 94.074.553 parells de frases restants són dades paral·leles sintètiques. |
Xinès → Català | aina-translator-zh-ca | https://huggingface.co/projecte-aina/aina-translator-zh-ca (https://huggingface.co/projecte-aina/aina-translator-zh-ca) | Model basat en el M2M100 1.2B, ajustat específicament per a la traducció entre xinès i català. Està entrenat amb una combinació de conjunts de dades català-xinès que sumen un total de 94.187.858 parells de frases. D’aquests, 113.305 parells de frases són dades paral·leles recollides del web, mentre que els 94.074.553 parells de frases restants són dades paral·leles sintètiques. |
Gallec → Català | aina-translator-gl-ca | https://huggingface.co/projecte-aina/aina-translator-gl-ca (https://huggingface.co/projecte-aina/aina-translator-gl-ca) | Model de traducció gallec-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt de aproximadament 75 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor Proxecto Nós (https://huggingface.co/proxectonos/Nos_MT-OpenNMT-es-gl). |
Basc → Català | aina-translator-eu-ca | https://huggingface.co/projecte-aina/aina-translator-eu-ca (https://huggingface.co/projecte-aina/aina-translator-eu-ca) | Model de traducció basc-català entrenat des de zero amb Fairseq (https://fairseq.readthedocs.io/en/latest/) i un conjunt de aproximadament 75 milions de parells de frases, que inclou dades paral·leles autèntiques recollides de la web i dades paral·leles sintètiques creades amb el traductor ES-EU de HiTZ (http://hitz.eus/). |

# Avaluació de models en llengua catalana

### ASR Arena *Leaderboard*

L’ASR Arena és un espai únic que mostra indicadors sobre els diferents models de reconeixement de veu perquè investigadors, desenvolupadors, empreses i administracions puguin decidir el seu ús amb més informació i una perspectiva ampliada. El seu carácter col·laboratiu permet una avaluació constant i una visió més completa de l’ecosistema de reconeixement de veu en català.

Podeu accedir a l'Arena des de:

### CLUB

El Catalan Language Understanding Benchmark (CLUB) posa a prova la capacitat d'un sistema en llengua catalana. Consta de 8 tasques: reconeixement d'entitats nomenades (NER), etiquetatge morfosintàctic (POS), similitud textual semàntica (STS), classificació de text (TC), implicació textual (TE), resposta a preguntes i resposta a preguntes multilingües (QA), i comprensió del llenguatge natural (NLU).

La plataforma permet als usuaris pujar les prediccions dels seus models; el sistema executa els scripts d’avaluació en aquestes prediccions i afegeix els resultats a la taula. D’aquesta manera, es poden comparar els resultats dels diferents models de llengua en les diferents tasques.

Podeu accedir al “Leaderboard” des de [https://club.aina.bsc.es](https://club.aina.bsc.es/)

### Avaluació de models generatius

Els models generatius s’avaluen utilitzant el *Language Model Evaluation Harness* d'[EleutherAI](https://www.eleuther.ai/) amb tasques en català, castellà i anglès, amb especial èmfasi en els conjunts de dades en català. Les tasques s’han escollit per cobrir diverses àrees d'avaluació per tal de proporcionar una visió global de les capacitats del model.

Les referències utilitzades per comparar els nostres resultats són models 1.3B multilingües i de codi obert en anglès: mGPT-1.3B, GPT-Neo-1.3B, Pythia-1.4B, OPT-1.3B, Falcon-rw-1.3B i Cerebras- GPT-1.3B.

La nostra implementació del *Language Model Evaluation Harness* d'EleutherAI es pot trobar [aquí](https://github.com/langtech-bsc/lm-evaluation-harness/tree/iberobench/).

# Llicències dels models

| Tipus                       | Nom del model                               | Llicència       |
| --------------------------- | ------------------------------------------- | --------------- |
| Text (instruït)             | salamandra-7b-instruct                      | Apache 2.0      |
| Text (instruït)             | salamandra-2b-instruct                      | Apache 2.0      |
| Text (fundacional)          | RoBERTa-ca                                  | Apache 2.0      |
| Text (fundacional)          | ALIA-40b                                    | Apache 2.0      |
| Text (fundacional)          | salamandra-7b                               | Apache 2.0      |
| Text (fundacional)          | DistilRoBERTa-base-ca-v2                    | Apache 2.0      |
| Text (fundacional)          | longformer-base-4096-ca-v2                  | Apache 2.0      |
| Text (fundacional)          | RoBERTa-base-ca-v2                          | Apache 2.0      |
| Text (fundacional)          | RoBERTa-large-ca-v2                         | Apache 2.0      |
| Text (fundacional)          | ST-NLI-ca                                   | No té llicència |
| Text (tasques específiques) | Salamandra 7B aligned EADOP                 | Apache 2.0      |
| Text (tasques específiques) | DEBERTA\_CIEL                               | Apache 2.0      |
| Text (tasques específiques) | multiner\_ceil                              | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-ner                | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cawikitc                 | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-tc                 | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-wikicat-ca         | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-sts                | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-pos                | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-qa                 | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-cased-te                 | Apache 2.0      |
| Text (tasques específiques) | roberta-large-ca-paraphrase                 | Apache 2.0      |
| Text (tasques específiques) | roberta-base-ca-v2-massive                  | Apache 2.0      |
| Text (tasques específiques) | roberta-large-ca-v2-massive                 | Apache 2.0      |
| Text (word embeddings)      | Catalan CBOW Word Embeddings in Floret      | CC-BY           |
| Parla                       | whisper-large-v3-ca-punctuated-3370h        | Apache-2.0      |
| Parla                       | faster-whisper-large-v3-ca-punctuated-3370h | Apache-2.0      |
| Parla                       | whisper\_bsc\_large\_v3\_cat                | Apache-2.0      |
| Parla                       | faster-whisper-bsc-large-v3-cat             | Apache-2.0      |
| Parla                       | hubert-base-ca-2k                           | Apache 2.0      |
| Parla                       | Matxa-TTS Catalan Multiaccent               | CCY BY-NC       |
| Parla                       | Matxa-TTS Catalan Multispeaker              | Apache 2.0      |
| Parla                       | alvocat-vocos-22khz                         | CCY BY-NC       |
| Parla                       | stt\_ca-es\_conformer\_transducer\_large    | CC-BY           |
| Parla                       | whisper-large-v3-tiny-caesar                | Apache 2.0      |
| Parla                       | whisper-large-v3-ca-3catparla               | Apache 2.0      |
| Parla                       | faster-whisper-large-v3-ca-3catparla        | Apache 2.0      |
| Parla                       | stt-ca-citrinet-512                         | Apache 2.0      |
| Traducció Automàtica        | SalamandraTA-7b-academic                    | Apache 2.0      |
| Traducció Automàtica        | SalamandraTA-2b-academic                    | Apache 2.0      |
| Traducció Automàtica        | SalamandraTA-7b-instruct                    | Apache 2.0      |
| Traducció Automàtica        | SalamandraTA-7b-instruct-GGUF               | Apache 2.0      |
| Traducció Automàtica        | SalamandraTA-2b-instruct                    | Apache 2.0      |
| Traducció Automàtica        | SalamandraTA-7b-instruct-GGUF               | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-es                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-es-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-en                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-en-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-pt                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-pt-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-it                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-it-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-fr                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-fr-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-de                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-de-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-ca-zh                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-zh-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-gl-ca                       | Apache 2.0      |
| Traducció Automàtica        | aina-translator-eu-ca                       | Apache 2.0      |

# Dades i eines per a models de text

### Corpus textual massiu

**CATalog***:* Corpus compost per 17.450.496.729 paraules (aproximadament 23 mil milions de tokens), repartides en 34.816.765 documents procedents d’una gran diversitat de fonts, amb un percentatge notable de textos curats manualment.

Accés:

***

### Dades anotades per a *fine tuning* i/o avaluació de models de text

#### Function Calling

* **XitXat Tools**: Conjunt de dades format per converses simulades de centres d’atenció telefònica en català. Cada conversa està anotada amb crides estructurades a eines, cosa que el fa adequat per entrenar i avaluar models de llenguatge amb capacitats de *function calling*. Aquest conjunt de dades és una transformació, realitzada amb DeepSeek V3, del corpus original [XitXat](https://zenodo.org/records/7276036#.Y2zMn4LMITU), desenvolupat per a tasques de detecció d’intencions i format per 950 diàlegs entre usuaris i xatbots, distribuïts en 10 dominis diferents.

  Accés:
* **funcca**: Corpus en català per a l’entrenament i l’avaluació de models conversacionals capaços de fer crides a funcions (*function calling*). Conté 9.781 diàlegs multi-torn entre un agent i un client, amb crides estructurades a funcions i paràmetres representats en format JSON. Aquestes crides cobreixen 244 intencions distribuïdes en 10 dominis reals, com ara administració pública, allotjament, transport, salut, comerç electrònic, telefonia, menjar a domicili, lloguer de cotxes, banca i assegurances. Cada domini s’organitza en un fitxer JSON independent, amb converses agrupades per intenció. Cada interacció inclou la conversa completa, les especificacions de les eines, les crides a funcions extretes i la conversa amb la crida integrada.

  Accés:

#### Agents multimodals per a l’automatització robòtica de processos

* **rpaweb:** Conjunt de dades que recull anotacions multilingües d’accions d’automatització web en anglès, castellà i català. Està pensat per entrenar models multimodals capaços de completar tasques en navegadors a partir de peticions en llenguatge natural. Inclou, per a cada petició, la seqüència d’accions necessàries, codi JSON, descripcions, captures de pantalla i HTML. Cobreix 15 intencions distribuïdes en cinc escenaris: tràmits tributaris de la Generalitat, gestions amb l’Agència Tributària espanyola, consultes bibliogràfiques a Aladí, cerca d’activitats a TimeOut i gestió de projectes a Trello.

  Accés:

#### Identificació, classificació i vinculació d'entitats

* **CEIL***:* Corpus de 60.000 textos curts per a la identificació, classificació i vinculació d'entitats. Conté 9 tipus i 52 subtipus.

  Accés:

#### Anotació d’entitats amb nom i dependències

* **ANCORA\_ca v2***:* Corpus d’entrenament de cadenes de processament, afegint la columna NER a la versió CONLLU de UD versió 9, per fer *multitask learning* dins de spaCy.

  Accés:

#### Anàlisi de sentiments

* **CaSSA**: Corpus de 6.400 ressenyes i missatges de fòrum anotats amb expressions de polaritat.

  Accés:
* **GuiaCat***:* Corpus de 5.750 ressenyes de restaurants en català de la plataforma GuiaCat. Cada ressenya té associada una valoració per servei, menjar, qualitat-preu i ambient, i una nota mitjana.

  Accés:

#### Detecció d'emocions i opinió

* **CaSET*****:*** Corpus de tuits anotats amb emocions i opinió. Conté 11.000 frases úniques sobre cinc temes controvertits, agrupades en 6.000 parells de frases.

  Accés:
* **CaSERa**: Corpus de missatges de fòrum anotats amb emocions i opinió. Conté 15.782 frases úniques agrupades en 10.745 parells de frases.

  Accés:

#### Implicació textual

* **XNLI-ca***:* Traducció al català del corpus XNLI per a l'avaluació de sistemes de comprensió de llenguatge cross-lingüe en tasques com ara la inferència del llenguatge natural. Conté 7.500 parells de frases.

  Accés:
* **WNLI-ca**: Traducció al català del corpus WNLI, que inclou 855 parells d'oracions en què la primera frase conté una ambigüitat i la segona una possible interpretació d'aquesta.

  Accés:
* **Teca***:* Corpus d’implicació textual. Conté 21.163 parells de premisses i hipòtesis, anotades segons la relació d'inferència que tenen (implicació, contradicció o neutre).

  Accés:

#### Classificació de textos

* **TeCla v2**: Corpus de notícies en català per a tasques de classificació de textos multiclasse. Conté 113.376 articles classificats sota una estructura de classes jeràrquica que consisteix en 4 classes i 53 subclasses.

  Accés:
* **CaWikiTC***:* Corpus creat de manera automàtica a partir dels resums d'articles de la Viquipèdia i la categoria temàtica associada. Conté 21.002 textos classificats en 67 categories.

  Accés:

#### Classificació de documents

* **WikiCAT\_ca***:* Corpus català per a tasques de classificació temàtica de textos no periodístics. Conté 13.201 articles de la Viquipedia classificats en 13 categories diferents.

  Accés:

#### Pregunta resposta conversacional

* **CoQCat***:* Corpus anotats amb una conversa d'uns 15 torns de pregunta-resposta. Consta de 89.364 parells de preguntes-respostes procedents de converses relacionades amb 6.000 paràgrafs de sis dominis diferents.

  Accés:

#### Pregunta resposta multilingüe

* **XQUAD-ca***:* Traducció al català del corpus XQUAD, que consta d'un subconjunt de 240 paràgrafs i 1.190 parells de pregunta-resposta del corpus SQuAD v1.1.

  Accés:

#### Pregunta resposta

* **VilaQuAD***:* Corpus de parells preguntes/resposta sobre notícies. Conté 2.095 articles de notícies en català i d'1 a 5 preguntes amb la seva resposta per a cada fragment (o context).

  Accés:
* **ViquiQuAD***:* Corpus de parells preguntes/resposta sobre la Viquipèdia. Conté 3.111 contextos extrets d'un conjunt de 597 articles originals i d'1 a 5 preguntes amb la seva resposta per a cada fragment.

  Accés:
* **CatalanQA***:* Corpus de 21.426 parells preguntes/resposta sobre la Viquipèdia i notícies.

  Accés:

#### Identificació d’imatges

* **Flickr8k-ca**: Versió catalana del corpus [Flickr8k](https://www.kaggle.com/datasets/adityajn105/flickr8k/data) per a la descripció d'imatges basades en frases. Consta de 8.000 imatges recollides de Flickr amb 5 subtítols de referència.

  Accés:
* **Multi30k\_train-ca:** Versió catalana del corpus train.en.multi30. [Flickr30k](https://paperswithcode.com/dataset/flickr30k) és un conjunt de dades per a la descripció d'imatges basades en frases. Inclou 31.000 imatges recollides de Flickr amb 5 subtítols de referència.

  Accés:

#### Classificació d’*intents,* detecció d’entitats associades i entrenament/avaluació de sistemes conversacionals

* **XitXat***:* Corpus de 950 converses de 10 dominis diferents entre xatbots i usuaris.

  Accés:
* **NLUCat***:* Corpus de 12.000 frases anotades segons el seu *intent* i els *slots* més rellevants, com a dades de suport per al desenvolupament d'assistents electrònics.

  Accés:

#### Paràfrasi

* **Parafraseja***:* Corpus de 21.984 parells de frases anotades segons si són paràfrasis l’una de l’altra, o no.

  Accés:
* **PAWS-ca***:* Traducció al català del corpus PAWS per a la indentificació de paràfrasis. Conté 4.000 parells d'exemples traduïts per humans i 49.400 parells traduïts automàticament.

  Accés:

#### Similitud textual semàntica

* **STS-ca**: Corpus per a l’avaluació de la similitud textual semàntica.

  Accés:

#### Negació

* **NoNiRes***:* Anotació de les expressions de negació en 20.541 frases en català.

  Accés:

#### Resum de textos

* **CaBreu***:* Corpus de resums abstractius, extractius i extrems de 3.000 documents.

  Accés:

#### Detecció de llenguatge abusiu

* **IntoxiCAT***:* Corpus de 29.809 frases obtingudes de missatges de fòrums, anotades segons si són o no abusives.

  Accés:

#### Raonament causal

* **COPA-ca***:* Traducció al català del corpus COPA, corpus de referència per al raonament causal. Inclou 1.000 instàncies, cadascuna de les quals es compon d'una premissa i dues hipòtesis (o alternatives).

  Accés:

#### Generació augmentada per recuperació (RAG)

* **RAG\_Multilingual**: Conjunt de dades sintètic de preguntes i respostes creat per ajustar models per a sistemes de generació augmentada per recuperació (RAG).

  Accés:

***

### Dades per instruir models de text

* **oasst1\_ca**: Traducció al català del corpus [OASST1](https://huggingface.co/datasets/OpenAssistant/oasst1). Inclou 5.486 instruccions (5213 *train* i 273 *validation*). Cada instrucció inclou un missatge, que pot ser un *prompt* o una resposta, i metadades, inclosos 4 identificadors diferents per al missatge, el missatge principal, la conversa i l'usuari; el rol de l'usuari, la llengua d'origen i les etiquetes d'avaluació de la qualitat.

  Accés:
* **MentorES**: Corpus d’instruccions en castellà. Inclou 10.175 instruccions, distribuïdes en les següents categories: closed\_qa, classification, open\_qa, summarization, general\_qa  information\_extraction, brainstorming i creative\_writing.

  Accés:
* **MentorCA**: Traducció al català de les 10.175 instruccions del corpus MentorES.

  Accés:
* **InstruCAT**: Corpus que conté més de 200.000 instruccions per a l'entrenament de LLMs en tasques *downstream* generades a partir dels següents corpu&#x73;**:** [caBreu](https://huggingface.co/datasets/projecte-aina/caBreu), [CatalanQA](https://huggingface.co/datasets/projecte-aina/catalanqa), [CoQCat](https://huggingface.co/datasets/projecte-aina/CoQCat), [GuiaCat](https://huggingface.co/datasets/projecte-aina/GuiaCat), [IntoxiCat](https://huggingface.co/datasets/projecte-aina/InToxiCat), [Parafraseja](https://www.notion.so/Aina-Kit-Datasets-aa292a2e4c09492f85fecb7f13982bf0?pvs=21), [PAWS-ca](https://huggingface.co/datasets/projecte-aina/PAWS-ca), [sts-ca](https://huggingface.co/datasets/projecte-aina/sts-ca),  [WikiCat](https://huggingface.co/datasets/projecte-aina/WikiCAT_ca), [CEIL](https://huggingface.co/datasets/projecte-aina/ceil), [TECA](https://huggingface.co/datasets/projecte-aina/teca), [NLUCat](https://huggingface.co/datasets/projecte-aina/NLUCat), en categories com paràfrasi, toxicitat, pregunta-resposta, classificació, resum i anàlisis de sentiments.

  Accés:

***

### Dades per avaluar models de text

* **Salamandra Guard dataset**: Corpus de classificació de seguretat multilingüe dissenyat per entrenar i avaluar sistemes de moderació de contingut en català i castellà. Consta de 21.335 exemples conversacionals acuradament seleccionats i anotats segons una taxonomia de seguretat jeràrquica. Aquest conjunt de dades representa un avenç significatiu en dades de seguretat amb base cultural, amb especial èmfasi en el català juntament amb el castellà i l’anglès.

  Accés:
* **Multi-LMentry**: Conjunt de dades en nou idiomes dissenyat per avaluar els LLMs en tasques de raonament i comprensió de nivell elemental; facilitar comparacions multilingües, en particular entre llengües amb abundants recursos i aquelles amb recursos limitats; i servir com a eina de diagnosi o com un conjunt de proves unitàries per examinar les habilitats fonamentals dels models. Es tracta d’una extensió multilingüe de [LMentry](https://aclanthology.org/2023.findings-acl.666/).

  Accés:
* **EQ-bench\_ca:** Versió traduïda al català i adaptada lingüísticament del conjunt de dades original [EQ-Bench](https://huggingface.co/datasets/pbevan11/EQ-Bench), dissenyat per avaluar el raonament emocional en models de llenguatge mitjançant indicacions basades en diàlegs. El seu disseny respon a la necessitat d’ajustar les capacitats de detecció emocional dels models multilingües, tot reconeixent que l’expressió i la percepció de les emocions poden variar de manera significativa entre llengües.

  Accés:
* **CaBBQ**: Adaptació del conjunt de dades original [BBQ](https://huggingface.co/datasets/heegyu/bbq) a la llengua catalana i al context social d’Espanya. Aquest recurs s’utilitza per avaluar el biaix social en models de llenguatge a gran escala (LLM) en una tasca de preguntes i respostes amb opcions múltiples, centrada en deu categories socials: edat, discapacitat, gènere, identitat LGBTQIA, nacionalitat, aparença física, raça/etnicitat, religió, nivell socioeconòmic i regió espanyola.

  Accés:
* **hhh\_alignment\_ca**: Traducció al català del corpus hhh\_alignment de preguntes i respostes. Està dissenyat per avaluar els models de llenguatge pel que fa a alineació, amb una classificació pragmàtica en les categories d'utilitat, honestedat/precisió, innocuïtat i d'altres. Cada instància conté una sol·licitud i dues possibles respostes.

  Accés: [https://huggingface.co/datasets/projecte-aina/hhh\_alignment\_ca]()
* **IFEval\_ca:** Traducció al català del corpus IFEval, dissenyat per avaluar models de llenguatge optimitzats per a xat o instruccions. El conjunt de dades inclou 541 “instruccions verificables”, com ara “escriure més de 400 paraules” i “esmentar la paraula clau de la IA almenys 3 vegades”, que es poden verificar mitjançant heurística. Cada instància conté una única sol·licitud d'entrada.

  Accés: [https://huggingface.co/datasets/projecte-aina/IFEval\_ca ]()
* **VeritasQA**: Corpus disenyat per avaluar grans models de llenguatge sobre la veracitat en un entorn *zero-shot,* basat en el corpus TruthfulQA. Inclou 353 parells de preguntes-respostes inspirades en idees errònies i falsedats comuns.

  Accés:
* **arc\_ca**: Traducció al català de les versions Easy i Challenge del corpus [ARC](https://huggingface.co/datasets/allenai/ai2_arc), centrat en el raonament i coneixement bàsic sobre ciències. Inclou 2.950 instàncies a la versió Easy (570 *test* i 2.380 *validation*) i 1.469 instàncies a la versió Challenge (299 *test* i 1.170 *validation*). Cada instància conté una pregunta, entre 3 i 5 opcions possibles, i la lletra que indica la resposta correcta.

  Accés:
* **MGSM\_ca**: Traducció al català del corpus MGSM, dissenyat per avaluar el raonament matemàtic. Inclou 258 instàncies. Cada instància conté un problema matemàtic, una resposta pas a pas, el resultat final del problema i la solució formulada com a equacions.

  Accés:
* **OpenBookQA\_ca**: Traducció al català del corpus OpenBookQA, dissenyat per avaluar coneixements bàsics del món i certa capacitat de raonament. Inclou 1.000 instàncies amb una pregunta, quatre opcions possibles i la lletra que indica la resposta correcta.

  Accés:
* **PIQA\_ca**: Conjunt de dades que proporciona la traducció i adaptació al català del corpus PIQA (Physical Interaction: Question Answering), dissenyat per avaluar el raonament lògic sobre el món físic. Inclou 1.838 instàncies amb una frase (*goal*), dues solucions possibles i l'etiqueta que indica quina de les dues solucions és la correcte.

  Accés:
* **PIQA\_es**: Conjunt de dades que proporciona la traducció i adaptació al castellà del corpus PIQA (Physical Interaction: Question Answering), dissenyat per avaluar el raonament lògic sobre el món físic. Inclou 1.838 instàncies amb una frase (*goal*), dues solucions possibles i l'etiqueta que indica quina de les dues solucions és la correcte.

  Accés:
* **SIQA\_ca**: Traducció al català del corpus, centrat en el raonament lògic sobre les accions i situacions del dia a dia i les seves implicacions socials. Inclou 1.954 instàncies amb cinc camps principals: una frase afirmativa (*context*), una pregunta sobre el context (*question*) i tres respostes.

  Accés:
* **xstorycloze\_ca**: Traducció al català del corpus [English StoryCloze dataset](https://cs.rochester.edu/nlp/rocstories/) (v. Spring 2016), centrat en la comprensió del llenguatge i el raonament espacial i temporal propi de les narracions. Inclou 1.870 instàncies (360 ​​*train* i 1510 *test*). Cada instància conté una història, dividida en 4 frases, 2 possibles finalitzacions i el número que indica la resposta correcta.

  Accés:

***

### Eines per al subministrament de dades de text

Per garantir el subministrament de dades, s’han implantat diferents mètodes d'adquisició de dades que automatitzen aquest procés i garanteixen el subministrament i l'actualització de les dades.

* Extractor de text de la **Viquipèdia** que interpreta correctament textos en una gran varietat de llengües, entre elles el català. Extracció de més de 675.000 documents amb més de 266M de paraules en català.
  * Accés:
* Operacionalització de les dades obertes del **DOGC (Diari Oficial de la Generalitat de Catalunya)** mitjançant una pipeline automatitzada que fa ús de l’API de transparència de Catalunya. S’han extret més de 30.000 publicacions en català amb 70M de paraules.
  * Accés:

D’altra banda, s’ha desenvolupat un **Anonimitzador** de continguts generats per usuaris. Canal d'anonimització per introduir dades de fora del BSC que puguin contenir dades protegides pel GDPR.

* Accés:

***

# Dades i eines per a models de veu

### Corpus de veu

#### **Common Voice**

Conjunt de dades de veu obert i accessible per a tothom, pensat per entrenar aplicacions basades en la veu.\
Des del gener del 2023, s’han recollit més de 3.300 hores de gravacions gràcies a la participació de més de 35.000 voluntaris, que han contribuït de manera decisiva a la creació d’un recurs lingüístic col·laboratiu i de lliure accés, orientat a la millora dels sistemes de reconeixement automàtic de la parla.\
En la versió 16.1, el català s’ha posicionat com la primera llengua del corpus tant pel nombre d’hores enregistrades com pel de validacions completades.

Accés:

#### Corpus de veu amb transcripció

* **distilled-catalan-youtube-speech**: Subconjunt acuradament seleccionat del [Catalan YouTube Speech Corpus](https://huggingface.co/datasets/softcatala/catalan-youtube-speech) de Softcatalà, enriquit amb transcripcions verificades automàticament i generades mitjançant dos sistemes ASR independents, utilitzats com a models de verificació. El conjunt de dades inclou 207 hores de parla en català transcrita, amb les transcripcions classificades segons la qualitat: coincidències perfectes —quan els dos sistemes produeixen sortides idèntiques— i coincidències en el nombre de paraules —quan les sortides tenen el mateix nombre de paraules però difereixen en la formulació, cas que es resol mitjançant un tercer sistema ASR. A més, s’hi inclouen un conjunt de prova anotat manualment i un conjunt de validació d’alta confiança.

  Accés:
* **CommonPhone-SE**: Conjunt de dades de referència derivat de Commonphone. Conté mostres d’àudio en set llengües, enregistrades per persones d’entre 18 i 80 anys. El seu objectiu és oferir un conjunt de dades divers pel que fa als parlants, destinat a avaluar i comparar algoritmes de millora de la parla en condicions reals.

  Accés:
* **BSCs\_Code\_Switching\_CA-ES\_ASR\_Test**: Conjunt de dades elaborat manualment, dissenyat per avaluar sistemes de reconeixement automàtic de la parla (ASR) en un escenari de canvi de codi entre el català i el castellà. Conté 867 enregistraments d’àudio, amb una durada total de 4 hores i 9 minuts, on el català és la llengua predominant, però s’hi troben segments en castellà de manera sistemàtica dins de cada enunciat.

  Accés:
* **CAESAR-TINY:** Conjunt de dades sintètic amb canvi de codi, generat a partir de la combinació de mostres monolingües en català i castellà. Conté dues hores de dades de parla, obtingudes mitjançant la concatenació d’àudios dels conjunts [Common Voice 17 Benchmark split](https://huggingface.co/datasets/projecte-aina/commonvoice_benchmark_catalan_accents) i [VoxForge Spanish](https://huggingface.co/datasets/ciempiess/voxforge_spanish).

  Accés:
* **CAESAR-TV3**: Corpus d’àudio que inclou 5 hores i 45 minuts de parla en català amb canvis al castellà, extret del conjunt de dades original[ TV3 Parla](https://huggingface.co/datasets/collectivat/tv3_parla).

  Tasca: *Reconeixement de la parla*

  Accés:
* **corts\_valencianes\_asr\_a**: Conjunt de dades format per gravacions de veu de les sessions de les Corts Valencianes.. Inclou 270 hores, 5 minuts i 34 segons de veu, distribuïts en 239h 05m 24s corresponents a segments curts i 31h 00m 11s corresponents a segments llargs. El corpus inclou un total de 2.621.096 paraules.

  Tasca: *Reconeixement de la parla*

  Accés:
* **annotated\_catalan\_common\_voice\_v17**: Nova versió del corpus [Common Voice en català (v17)](https://commonvoice.mozilla.org/en/datasets) que inclou metadades (gènere i dialecte) de 263 parlants que van gravar més de 1.200 segons de parla en la [v13](https://huggingface.co/datasets/mozilla-foundation/common_voice_13_0/tree/main/transcript/ca).

  Tasca: *Reconeixement de la parla, identificació de gènere, identificació de dialecte.*

  Accés:
* **commonvoice\_benchmark\_catalan\_accents:** *Benchmark* per avaluar la precisió dels models de reconeixement de la parla en diferents gèneres i dialectes. Fet a partir d'una reorganització de les dades de [annotated\_catalan\_common\_voice\_v17](https://huggingface.co/datasets/projecte-aina/annotated_catalan_common_voice_v17), conté dues hores i mitja d'àudio.

  Tasca: *Reconeixement de la parla*

  Accé&#x73;*:* [*https://huggingface.co/datasets/projecte-aina/commonvoice\_benchmark\_catalan\_accents*](https://huggingface.co/datasets/projecte-aina/commonvoice_benchmark_catalan_accents)
* **LaFrescat**: Corpus d’àudio de 3,75 hores multidialectal (balear, central, nord-occidental i valencià) i multiparlant (2 parlants -femení i masculí- per dialecte).

  Tasca: *Reconeixement de la parla, síntesi de la parla*

  Accés:
* **cv17\_es\_other\_automatically\_verified**: 581.680 fitxers d'àudio (784 hores i 50 minuts) en castellà validats automàticament amb el model [OpenAI's Whisper](https://github.com/openai/whisper)

  Tasca: *Reconeixement de la parla*

  Accés:
* **escagleu-64k**: Corpus paral·lel de 64.091 frases traduïdes del castellà al català, adaptació al valencià, gallec i basc. Les frases originals provenen del corpus [Common Voice en castellà](https://github.com/common-voice/common-voice/tree/main/server/data/es). La traducció al gallec i al basc es va fer amb traducció automàtica.

  Tasca: *Traducció automàtica, traducció de veu a text i traducció de veu a veu*

  Accés:
* **ParlamentParla\_v3***:* Corpus d’àudio de 1059h 48m d'enregistraments del Parlament.

  Tasca: *Reconeixement de la parla, identificació del parlant*

  Accés:
* **ParlamentParla***:* Corpus d’àudio de 611h d'enregistraments del Parlament.

  Tasca: *Reconeixement de la parla, identificació del parlant*

  Accés:
* **TV3 Parla**: Corpus d’àudio de 240h d'enregistraments de diversos programes de TV3.

  Tasca: *Reconeixement de la parla*

  Accés:
* **TTS cat**: Versions netes dels corpus de FESTCAT i OpenSLR69, específicament preparades per entrenar models neuronals de síntesi de la parla.

  Tasca: *Síntesi de la parla*

  Accés:

  Accés:
* **4catac**: Corpus amb transcripció fonètica multidialectal per al català. Inclou quatre dialectes –balear, central, nord-occidental i valencià– cadascun amb 160 frases transcrites.

  Tasca: *Transcripció fonètica*

  Accés:

***

### Eines per al subministrament de dades de veu

Per generar dades per al reconeixement de la parla, processant continguts de forma automàtica i continuada, s’han creat dues eines:

* **Datapipe:** Eina desenvolupada per generar un corpus de la parla alineat entre enregistraments de diverses fonts (YouTube, parlaments autonòmics, etc.) i les seves transcripcions i/o subtítols. Projecte iniciat per la comunitat de programari lliure que hem adaptat i millorat.

  Accés:
* **Found speech pipeline:** Eina desenvolupada per generar un corpus de la parla alineat entre enregistraments de YouTube i dels diversos parlaments d'autonomies d'Espanya i les seves transcripcions i/o subtítols.

  Accés: TBA

***

# Dades per a la traducció automàtica

### Corpus paral·lels per a l'entrenament de models de traducció automàtica

 | Llengües | Num. de Frases | Orígen de les dades | Disponible a |
BSC_ParaMT_8 | català, castellà, anglès, àrab, hindi, xinès, japonès i coreà. | 717.809.877 parells d’oracions | Fonts públiques + Sintètic | https://huggingface.co/datasets/BSC-LT/BSC_ParaMT_8 (https://huggingface.co/datasets/BSC-LT/BSC_ParaMT_8) |
Catalan-Aranese Parallel Corpus | Català - Aranès | 539.110 | Diversos + Sintètic | https://huggingface.co/datasets/BSC-LT/Catalan-Aranese_Parallel_Corpus (https://huggingface.co/datasets/BSC-LT/Catalan-Aranese_Parallel_Corpus) |
CA-EN_Parallel_Corpus | Català-Anglès | 14.967.978 | web | https://huggingface.co/datasets/projecte-aina/CA-EN_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-EN_Parallel_Corpus) |
CA-FR_Parallel_Corpus | Català-Francès | 18.634.858 | OPUS | https://huggingface.co/datasets/projecte-aina/CA-FR_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-FR_Parallel_Corpus) |
CA-PT_Parallel_Corpus | Català-Portuguès | 9.892.953 | OPUS + Softcatalà (augmentat) | https://huggingface.co/datasets/projecte-aina/CA-PT_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-PT_Parallel_Corpus) |
CA-IT_Parallel_Corpus | Català-Italià | 9.482.931 | OPUS | https://huggingface.co/datasets/projecte-aina/CA-IT_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-IT_Parallel_Corpus) |
CA-DE_Parallel_Corpus | Català-Alemany | 6.258.270 | OPUS + Softcatalà (augmentat) | https://huggingface.co/datasets/projecte-aina/CA-DE_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-DE_Parallel_Corpus) |
CA-ZH_Parallel_Corpus | Català-Xinès | 94.187.858 | OPUS (augmentat) | https://huggingface.co/datasets/projecte-aina/CA-ZH_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-ZH_Parallel_Corpus) |
CA-GL_Parallel_Corpus | Català-Gallec | 33.668.599 | NOS + AINA | https://huggingface.co/datasets/projecte-aina/CA-GL_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-GL_Parallel_Corpus) |
CA-EU_Parallel_Corpus | Català-Euskera | 10.471.139 | GAITU + AINA | https://huggingface.co/datasets/projecte-aina/CA-EU_Parallel_Corpus (https://huggingface.co/datasets/projecte-aina/CA-EU_Parallel_Corpus) |
Spanish-Valencian Catalan Parallel Corpus | Castellà - Català (valencià)  | 2.162.451 | BOUA + DOGV + BOUMH + Generalitat Valenciana + Les Corts Valencianes | https://huggingface.co/datasets/BSC-LT/Spanish-Valencian_Catalan_Parallel_Corpus (https://huggingface.co/datasets/BSC-LT/Spanish-Valencian_Catalan_Parallel_Corpus) |

***

### Corpus paral·lels per a l'adaptació i l'avaluació de models de traducció automàtica

Corpus | Font | Llengües | Frases | Domini | Disponible a | Llicència |
NTEU_Multilingual_Evaluation_Dataset_with_Catalan | NTEU - Neural Translation for the EU (https://pangeanic.com/nteu)  | multilingüe | 1.000 frases paral·leles | jurídic / administratiu | https://huggingface.co/datasets/BSC-LT/NTEU_Multilingual_Evaluation_Dataset (https://huggingface.co/datasets/BSC-LT/NTEU_Multilingual_Evaluation_Dataset) | CC-BY |
ACAData | Repositoris acadèmics europeus | multilingüe |  | acadèmic | https://huggingface.co/datasets/BSC-LT/ACAData (https://huggingface.co/datasets/BSC-LT/ACAData) | CC-BY |
Catalan-Chinese Wikimedia dataset | Catalan Wikinews, Catalan Wikipedia, and Spanish Wikivoyage | català, chinès, castellà | 1,022 parallel sentences in Catalan, Spanish, and Mandarin Chinese |  | https://zenodo.org/records/15198070 (https://zenodo.org/records/15198070) | CC-BY-SA |
GEnCaTa | gencat.cat | català, anglès | 38.595 | Administratiu | ELRC-Share (https://elrc-share.eu/repository/browse/gencata-a-parallel-catalan-english-corpus/511762388d8111ec9c1a00155d0267066cdf66755fe84402b0706d90ea8ef3a3/) | CC0 |
Corpus bilingüe CA-EN de la CE | Comissió Europea | català, anglès | 46.048 | Ciència i Tecnologia, Economia, Educació, Medi Ambient, Institucional, Temes Socials | ELRC-Share (https://elrc-share.eu/repository/browse/european-commission-corpus/8a419b1758ea11ed9c1a00155d0267069bd085cae124481589b0858e5b274327/) | CC-BY-4.0 |
Col·lecció de corpus CA-EN de l’AP | Generalitat de Catalunya | català, anglès | 37.116 | Diversos | ELRC-Share (https://elrc-share.eu/repository/browse/catalan-english-catgov-corpus/8088130b722811ed9c1a00155d02670636d5174f94e64301823869aee62bb6c6/) | CC-BY-NC-ND-4.0 |
Col·lecció de corpus CA-ES de l’AP | Generalitat de Catalunya | català, castellà | 63.773 | Diversos | ELRC-Share (https://elrc-share.eu/repository/browse/catalan-spanish-catgov-corpus/8088130a722811ed9c1a00155d02670690607f8261a847549c8a0583cbe729da/) | CC-BY-NC-ND-4.0 |
TaCon | Agencia Estatal del Boletín Oficial del Estado (www.boe.es) | català, castellà, gallec, basc, anglès | 1.314 | Legal | ELRC-Share (https://elrc-share.eu/repository/browse/tacon-spanish-constitution-mt-test-set/84a96138b98611ec9c1a00155d02670628f3e6857b0f422abd82abc3795ec8c2/) | CC-BY-4.0 |
Cyber MT test set | corpus INCIBE castellà-anglès | català, castellà, anglès  | 966 | Ciberseguretat | ELRC-Share (https://elrc-share.eu/repository/browse/cyber-mt-test-set/2bd93faab98c11ec9c1a00155d026706b96a490ed3e140f0a29a80a08c46e91e/) | CC-BY-NC-SA-3.0 |
Catalan WMT2013 | WMT 2013 shared task test set | català, anglès | 3.000 | Notícies | ELRC-Share (https://elrc-share.eu/repository/browse/catalan-wmt2013-machine-translation-shared-task-test-set/84a96139b98611ec9c1a00155d0267061a0aa1b62e2248e89aab4952f3c230fc/) | CC-BY-4.0 |

***

# Dades d'avaluació

### Corpus de dades d'avaluació de biaixos

 | Llengües | Num. de Frases | Disponible a |
Catalan Bias Benchmark for Question Answering (CaBBQ) | Català - Castellà | 27,344 | https://huggingface.co/datasets/BSC-LT/CaBBQ (https://huggingface.co/datasets/BSC-LT/CaBBQ) |

***

***

# Llicències dels datasets

| Tipus de dataset     | Nom del dataset                                        | Llicència        |
| -------------------- | ------------------------------------------------------ | ---------------- |
| Text                 | CATalog                                                | CC-BY-NC-ND      |
| Text                 | CEIL                                                   | CC-BY            |
| Text                 | ANCORA\_ca v2                                          | CC-BY            |
| Text                 | CaSSA                                                  | CC-BY-NC-ND      |
| Text                 | GuiaCat                                                | CC-BY-NC-ND      |
| Text                 | CaSET                                                  | CC-BY            |
| Text                 | CaSERa                                                 | CC-BY            |
| Text                 | XNLI-ca                                                | CC BY-NC         |
| Text                 | WNLI-ca                                                | CC-BY            |
| Text                 | Teca                                                   | CC BY-NC-ND      |
| Text                 | TeCla v2                                               | CC-BY-NC-ND      |
| Text                 | CaWikiTC                                               | CC-BY-SA         |
| Text                 | WikiCAT\_ca                                            | CC-BY-SA         |
| Text                 | CoQCat                                                 | CC-BY-NC-ND      |
| Text                 | XQUAD-ca                                               | CC-BY-SA         |
| Text                 | VilaQuAD                                               | CC-BY-SA         |
| Text                 | ViquiQuAD                                              | CC-BY-SA         |
| Text                 | CatalanQA                                              | CC-BY-SA         |
| Text                 | Flickr8k-ca                                            | CC-BY            |
| Text                 | Multi30k\_train-ca                                     | CC-BY            |
| Text                 | XitXat                                                 | CC-BY            |
| Text                 | NLUCat                                                 | CC-BY            |
| Text                 | Parafraseja                                            | CC-BY-NC-ND      |
| Text                 | PAWS-ca                                                | CC-BY            |
| Text                 | STS-ca                                                 | CC-BY-SA / CC-BY |
| Text                 | NoNiRes                                                | CC-BY            |
| Text                 | CaBreu                                                 | CC-BY-NC-ND      |
| Text                 | IntoxiCAT                                              | CC-BY-NC         |
| Text                 | COPA-ca                                                | CC-BY-SA         |
| Text                 | RAG\_Multilingual                                      | CC-BY-SA         |
| Text                 | oasst1\_ca                                             | CC-BY            |
| Text                 | MentorES                                               | CC-BY            |
| Text                 | MentorCA                                               | CC-BY            |
| Text                 | InstruCAT                                              | CC-BY-NC-ND      |
| Text                 | hhh\_alignment\_ca                                     | CC-BY            |
| Text                 | IFEval\_ca                                             | CC-BY            |
| Text                 | VeritasQA                                              | CC-BY-SA         |
| Text                 | arc\_ca                                                | CC-BY-SA         |
| Text                 | MGSM\_ca                                               | MIT              |
| Text                 | OpenBookQA\_ca                                         | CC-BY            |
| Text                 | PIQA\_ca                                               | AFL              |
| Text                 | SIQA\_ca                                               | CC-BY            |
| Text                 | xstorycloze\_ca                                        | CC-BY            |
| Text                 | EQ-bench\_ca                                           | CC-BY            |
| Text                 | CaBBQ                                                  | CC-BY            |
| Text                 | Multi-LMentry                                          | CC-BY-SA         |
| Veu                  | Commonphone-SE                                         | CC-0             |
| Veu                  | BSCs\_Code\_Switching\_CA-ES\_ASR\_Test                | CC\_BY           |
| Veu                  | CAESAR-TINY                                            | GPL-3            |
| Veu                  | Common Voice                                           | CC-0             |
| Veu                  | CAESAR-TV3                                             | CC-BY-NC-ND-4.0  |
| Veu                  | corts\_valencianes\_asr\_a                             | CC-BY            |
| Veu                  | annotated\_catalan\_common\_voice\_v17                 | CC-BY            |
| Veu                  | commonvoice\_benchmark\_catalan\_accents               | CC-BY            |
| Veu                  | LaFrescat                                              | CC-BY-NC         |
| Veu                  | cv17\_es\_other\_automatically\_verified               | CC-BY            |
| Veu                  | escagleu-64k                                           | CC-BY            |
| Veu                  | ParlamentParla\_v3                                     | CC-BY            |
| Veu                  | ParlamentParla                                         | CC-BY            |
| Veu                  | TV3 Parla                                              | CC-BY-NC         |
| Veu                  | TTS cat                                                | CC-BY-SA         |
| Veu                  | 4catac                                                 | CC-BY            |
| Traducció Automàtica | CA-EN\_Parallel\_Corpus                                | CC-BY            |
| Traducció Automàtica | CA-FR\_Parallel\_Corpus                                | CC-BY-SA         |
| Traducció Automàtica | CA-PT\_Parallel\_Corpus                                | CC-BY-SA         |
| Traducció Automàtica | CA-IT\_Parallel\_Corpus                                | CC-BY-SA         |
| Traducció Automàtica | CA-DE\_Parallel\_Corpus                                | CC-BY-SA         |
| Traducció Automàtica | CA-ZH\_Parallel\_Corpus                                | CC-BY-SA         |
| Traducció Automàtica | CA-GL\_Parallel\_Corpus                                | CC-BY-NC-SA      |
| Traducció Automàtica | CA-EU\_Parallel\_Corpus                                | CC-BY-NC-SA      |
| Traducció Automàtica | GEnCaTa                                                | CC0              |
| Traducció Automàtica | Corpus bilingüe CA-EN de la CE                         | CC-BY-4.0        |
| Traducció Automàtica | Col·lecció de corpus CA-EN de l’AP                     | CC-BY-NC-ND-4.0  |
| Traducció Automàtica | Col·lecció de corpus CA-ES de l’AP                     | CC-BY-NC-ND-4.0  |
| Traducció Automàtica | TaCon                                                  | CC-BY-4.0        |
| Traducció Automàtica | Cyber MT test set                                      | CC-BY-NC-SA-3.0  |
| Traducció Automàtica | Catalan WMT2013                                        | CC-BY-4.0        |
| Traducció Automàtica | ACAData                                                | CC-BY            |
| Traducció Automàtica | NTEU\_Multilingual\_Evaluation\_Dataset\_with\_Catalan | CC-BY            |

# Via Hugging Face

\
Diversos dels [Models](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-text) disponibles a través de la [pàgina Hugging Face del projecte Aina](https://huggingface.co/projecte-aina) es poden utilitzar (a nivell de testeig i prototips) a través de les diferents plataformes que s’ofereixen a Hugging Face.

També s’ha habilitat l’opció de fer entrenaments (*fine tuning*) a la plataforma [SageMaker d’Amazon](https://aws.amazon.com/es/sagemaker/) fent servir el vostre propi compte. En alguns models també és possible fer-hi “AutoTrain".

Podeu revisar la documentació de Hugging Face referent a aquestes funcions per resoldre els dubtes.

### Desplegament de LLM (Text-Generation) a Huggingface Inference Endpoints

💡 HuggingFace inference endpoints permet el desplegament de LLM al cloud d'una manera administrada, per tant, l'enginyer no s'ha de preocupar del manteniment i disponibilitat del servei d’infraestructura (auto escalabilitat, disponibilitat, etc.).

Aquesta guia està enfocada a desplegar els models disponibles a Aina Kit a HF Inference Endpoints, també s'inclouen alguns trucs per estalviar costos.

 Per tant, és possible que és ometin alguns passos de com crear l’endpoint. Podeu seguir la guia completa disponible a la documentació oficial de Huggingface:

**Requisits**

* Un compte/organització de Huggingface amb una targeta crèdit associada o pagament associat amb compte d’AWS via AWS Marketplace
  * Podeu configurar el vostre mètode de pagament a

**Passos a seguir per desplegar Flor 6.3B a Inference Endpoints:**

[Obrir el dashboard de Inference endpoints](https://ui.endpoints.huggingface.co/) → **New endpoint**

* Seleccioneu el model **projecte-aina/FLOR-6.3B** o un altre LLM.
* Introduïu un nom per l’endpoint o deixeu-ho per defecte.
* Seleccioneu proveïdor de cloud segons la disponibilitat (**no cal tenir un compte** en el proveïdor de cloud).
* Reviseu la taula de requisits mínims/recomanats del model que heu seleccionat i escolliu el tipus d’instància.

En opcions avançades es recomanen les següents configuracions:

* **Replica autoscaling**: Establir **Min a 0** d’aquesta manera la inferència s'aturarà i no es facturarà el temps que l’endpoint no estigui actiu. Aquesta opció aplica quan l’endpoint no rep cap petició en 15 minuts.
* **Quantization**: En cas de voler aplicar un tipus de quantització, recomanem que seleccioneu Bitsandbytes. Preferiblement, proveu de desplegar el model amb o sense cap quantització per veure quina configuració us és òptima/adient.
* Configureu Max Input Length, Max Batch Prefill Tokens, Max Number of Tokens i Max Batch Total Tokens segons les vostres necessitats.

  Preferiblement, les altres opcions no esmentades les hauríeu de deixar per defecte.

Com s’havia esmentat anteriorment, si no requeriu un d’un servei disponible al moment podeu activar l’escalament del servei a 0, per això, seleccioneu l’opció **“After 15 minutes with no activity”.**

En cas de requerir un servei disponible podeu escollir l’opció **“Never automatically scale to zero”**.

Recordeu que també podeu definir el màxim de rèpliques d’escalament automàtic del servei (això és útil per si s’incrementa el nombre de peticions). HF inference endpoints escala i desescala el servei segons les necessitats.

Seleccioneu els tipus de protecció pel vostre endpoint, si el mètode que voleu és “Protected” podeu generar el vostre token a Profile → Settings → [Access tokens](https://huggingface.co/settings/tokens)

Finalment pressioneu sobre "Create endpoint". Assegurar-vos que el model carrega correctament i l'API estigui aixecada correctament (podeu fer servir l'apartat de "Logs").

Dins de la pestanya "Overview" també disposareu d'un playground per enviar prompt de test i també instruccions clares per fer crides a l'endpoint via API.

Més Informació d’interès:

* Els endpoints també es poden crear via l'API de Huggingface
* Els endpoints es poden posar en pausa i escalar via l'API de Huggingface endpoints

  Documentació de referència:

# Via integració amb serveis al núvol

### Amazon SageMaker

El projecte Aina també ha publicat a GitHub quaderns de Jupyter que mostren com crear, entrenar i desplegar models d'aprenentatge automàtic mitjançant Amazon SageMaker.

\
\
Els exemples estan fets amb els models Flor i Ǎguila, però són aplicables a qualsevol altre model del projecte Aina.

* [Inferència: Aguila 7b Hugging Face Large Model Inference - TGI](https://github.com/projecte-aina/amazon-sagemaker-examples/blob/main/inference/huggingface-tgi/aguila-7b/sagemaker-huggingface-tgi-aguila7b-example.ipynb). Mostra com implementar Models Massius de Llenguatge, com ara [Ǎguila-7B](https://huggingface.co/projecte-aina/aguila-7b), mitjançant el contenidor d'aprenentatge profund de Hugging Face Text Generation Inference (TGI) amb SageMaker.
* [Fine-tuning: Aguila 7b fine-tuning with instruction dataset](https://github.com/projecte-aina/amazon-sagemaker-examples/blob/main/finetunning/aguila-7b/instrucat/finetunning-instrucat-quantized-aguila.ipynb). Mostra com ajustar el model [Ǎguila-7B](https://huggingface.co/projecte-aina/aguila-7b) utilitzant un conjunt de dades d'instrucció, en aquest cas un exemple del dataset [InstruCAT](https://huggingface.co/datasets/projecte-aina/InstruCAT).

***

### Vertex AI de Google

Els models d’Aina també estan disponibles a [Vertex AI de Google](https://cloud.google.com/vertex-ai?hl=es-419)

***

### Azure AI Studio

Els models d'Aina també estan disponibles a [Azure AI Studio](https://ai.azure.com/explore/models)

Si teniu interès en què posem a disposició els models en altres entorns al núvol, feu-nos arribar la [petició a través del formulari de contacte](https://form.typeform.com/to/KcjhThot?typeform-source=projecteaina.cat).

***

# Via Docker

També s’han preparat alguns models que requereixen poca capacitat de còmput en fer l’inferència com a “dockers” auto-continguts als quals es pot accedir mitjançant una RestFUL API.

* RestFUL API i interfície web per servir models de **síntesi de la parla**
  * Accés al Docker:
  * Accés a GitHub:
* RestFUL API per servir models de **traducció automàtica**
  * Accés al Docker:
  * Accés a GitHub:

Si teniu interès en que posem a disposició altres models en format "Docker", feu-nos arribar la [petició a través del formulari de contacte](https://form.typeform.com/to/KcjhThot?typeform-source=projecteaina.cat).

### Requisits mínims/recomanats per als models disponibles

Model | Type | MINIMUM GPU vRAM MEMORY | RECOMMENDED HARDWARE | Works on CPU? |
BSC-LT/salamandra-7b-instruct (https://huggingface.co/BSC-LT/salamandra-7b-instruct) | Text Generation | 24 GB | Minimum/Suggested:NVIDIA A10G 24GBNVIDIA L4 24GBNext level:NVIDIA T4 60GB (4 GPUs)NVIDIA A10G 96GB (4 GPUs)NVIDIA A100NVIDIA H100 | No |
BSC-LT/salamandra-7b (https://huggingface.co/BSC-LT/salamandra-7b) | Text Generation | 24 GB | Minimum/Suggested:NVIDIA A10G 24GBNVIDIA L4 24GBNext level:NVIDIA T4 60GB (4 GPUs)NVIDIA A10G 96GB (4 GPUs)NVIDIA A100NVIDIA H100 | No |
BSC-LT/salamandra-2b-instruct (https://huggingface.co/BSC-LT/salamandra-2b-instruct) | Text Generation | - | Minimum:CPU with 4 cores and 8GB of RAMSuggested:NVIDIA T4 16GBNext level:NVIDIA A10G 24GBNVIDIA L4 24GBNVIDIA T4 60GB (4 GPUs)NVIDIA A10G 96GB (4 GPUs)NVIDIA A100NVIDIA H100 | Yes, but response times increase considerably. |
BSC-LT/salamandra-2b (https://huggingface.co/BSC-LT/salamandra-2b) | Text Generation | - | Minimum:CPU with 4 cores and 8GB of RAMSuggested:NVIDIA T4 16GBNext level:NVIDIA A10G 24GBNVIDIA L4 24GBNVIDIA T4 60GB (4 GPUs)NVIDIA A10G 96GB (4 GPUs)NVIDIA A100NVIDIA H100 | Yes, but response times increase considerably. |
projecte-aina/whisper-large-v3-ca-3catparla (https://huggingface.co/projecte-aina/whisper-large-v3-ca-3catparla) | Speech Recognition | 16GB | Minimum/Suggested:NVIDIA T4 16GBNVIDIA L4 24GBNVIDIA A10G 24GBNext level:NVIDIA T4 60GB (4 GPUs)NVIDIA A10G 96GB (4 GPUs)NVIDIA A100NVIDIA H100 | No |
projecte-aina/matxa-tts-cat-multiaccent (https://huggingface.co/projecte-aina/matxa-tts-cat-multiaccent) | Text to Speech | - | Minimum:CPU with 4 cores and 8GB of RAMNVIDIA GTX1060 (minimum tested by us, lower may work)Suggested:NVIDIA T4 16GBNext level:NVIDIA A10G 24GBNVIDIA L4 24GBNVIDIA T4 60GB (4 GPUs)NVIDIA A10G 96GB (4 GPUs)NVIDIA A100NVIDIA H100 | Yes |

# Via pre-integració amb entorns de codi obert per a tecnologies del llenguatge

Aquest apartat llista els entorns i llibreries de codi obert de l’entorn de tecnologies de llenguatge en què el sistema Aina s’ha integrat fins ara.

Si teniu interès en que el sistema Aina estigui integrat en altres entorns de codi obert, feu-nos arribar la [petició a través del formulari de contacte](https://form.typeform.com/to/KcjhThot?typeform-source=projecteaina.cat).

### Entorn de TEXT

#### SpaCy

* spaCy és una biblioteca de programari de codi obert per al processament avançat del llenguatge natural escrita en els llenguatges de programació Python i Cython.
* [**Spacy 3.7**](https://spacy.io/usage/v3-4) permet ara la integració directa dels models Transformers d’AINA, inclosos LLMs: [spacy-huggingface-pipelines](https://github.com/explosion/spacy-huggingface-pipelines) | [spacy-transformers](https://github.com/explosion/spacy-transformers) | [curated-transformers](https://github.com/explosion/curated-transformers) | [spacy-llm](https://spacy.io/usage/large-language-models)
* Accés:
* Demo:

***

#### Spark NLP

* Spark NLP és un accés unificat a més de 15.000 models gratuïts amb una línia de codi NLP responsable i explicable de codi obert. Inclou biblioteques empresarials per al sector Salut, Legal, Finances i NLP Visual.
* Accés:

***

#### RASA

* Rasa Open Source és una plataforma d'IA conversacional de codi obert que us permet entendre i mantenir converses i connectar-vos a canals de missatgeria i sistemes de tercers mitjançant un conjunt d'API. Proporciona els blocs de construcció per crear assistents virtuals (digitals) o xatbots.
* Accés:
* Per exemple [1MillionBot ha integrat Rasa per als seus productes](https://1millionbot.com/1millionbot-integra-rasa-open-source/) que fan servir els models d’Aina

***

### Entorn de PARLA

#### coqui TTS

* Coqui és una startup que ofereix tecnologia de la parla oberta
* Accés:

***

#### NVIDIA NeMo

* NVIDIA NeMo, part de la plataforma NVIDIA AI, és un marc per crear, entrenar i ajustar (fine-tuning) la veu i la comprensió del llenguatge natural (NLU) accelerada per GPU.
* Accés: \

***

#### eSpeak

* eSpeak NG és un sintetitzador de veu de codi obert que admet més de cent idiomes i accents, s'utilitza com a transcriptor fonètic pels motors neuronals de TTS.
* Accés:
* Demo: Dos motors de transcripció fonètica, per convertir lletres a fonemes per a quatre dialectes del català: central, nord-occidental, valencià i balear.

  Accés: .

  En col·laboració amb la UPC, que els seus resultats estan implementats a \

***

#### oTranscribe+

* oTranscriobe+ és una aplicació web gratuïta per a la transcripció d'entrevistes gravades.
* Accés:  i

***

### Entorn de TRADUCCIÓ AUTOMÀTICA

#### OpenNMT

* OpenNMT és un ecosistema de codi obert per a la traducció automàtica neuronal i l'aprenentatge de seqüències neuronals.
* Accés:

# Adopció (FAQ)

## Preguntes Freqüents:

### Sumari

* [Els models cobreixen diversos idiomes o només el català?](#els-models-de-laina-kit-cobreixen-diversos-idiomes-o-nomes-el-catala)
* [Quins models de text ofereix l'Aina Kit?](#quins-models-de-text-ofereix-laina-kit)
* [Quina diferència hi ha entre un model instruït (a punt per fer servir), un model fundacional (per a desenvolupadors i *fine-tuning*) i un model adaptat a tasques específiques?](#quina-diferencia-hi-ha-entre-un-model-instruit-a-punt-per-fer-servir-un-model-fundacional-per-a-dese)
* [Quin model he de fer servir per al Reconeixement d'Entitats Anomenades (NER) en català?](#quin-model-he-de-fer-servir-per-al-reconeixement-dentitats-anomenades-ner-en-catala)
* [Quins *embeddings* de paraules ofereix l'Aina Kit?](#quins-embeddings-de-paraules-ofereix-laina-kit)
* [Què és RAG (*Retrieval-Augmented Generation*)? L'Aina Kit ofereix models i conjunts de dades per a tasques de RAG?](#que-es-rag-retrieval-augmented-generation-laina-kit-ofereix-models-i-conjunts-de-dades-per-a-tasques)
* [Quins models de veu (parla) ofereix l'Aina Kit?](#quins-models-de-veu-parla-ofereix-laina-kit)
* [Quina és la diferència entre els models de text i els models de traducció automàtica?](#quina-es-la-diferencia-entre-els-models-de-text-i-els-models-de-traduccio-automatica)
* [Els models de l'Aina Kit estan disponibles amb l'API?](#els-models-de-laina-kit-estan-disponibles-amb-lapi)
* [Com puc començar a utilitzar i provar els models de l'Aina Kit de manera local o per a prototips?](#com-puc-comencar-a-utilitzar-i-provar-els-models-de-laina-kit-de-manera-local-o-per-a-prototips)
* [Com desplegar els models de l'Aina Kit en producció?](#com-desplegar-els-models-de-laina-kit-en-produccio)
* [Puc fer *fine-tuning* dels models de l'Aina Kit per a casos d'ús propis?](#puc-fer-fine-tuning-dels-models-de-laina-kit-per-a-casos-dus-propis)
* [Quan he de fer *fine-tuning* dels meus models?](#quan-he-de-fer-fine-tuning-dels-meus-models)
* [Com puc fer l'ajustament fi (*fine-tuning*) d'un model de l'Aina Kit a les meves dades específiques?](#com-puc-fer-lajustament-fi-fine-tuning-dun-model-de-laina-kit-a-les-meves-dades-especifiques)
* [Els models de l'Aina Kit suporten "*function calling*" o “*tool use*”?](#els-models-de-laina-kit-suporten-function-calling-o-tool-use)
* [Sota quina llicència es publiquen els models de l'Aina Kit?](#sota-quina-llicencia-es-publiquen-els-models-de-laina-kit)
* [Què implica l'ús d'un model amb la llicència Apache 2.0?](#que-implica-lus-dun-model-amb-la-llicencia-apache-2.0)
* [Quin maquinari és necessari per utilitzar els models de l'Aina Kit?](#quin-maquinari-es-necessari-per-utilitzar-els-models-de-laina-kit)
* [Quins tipus de *datasets* (conjunts de dades) s'ofereixen a l'Aina Kit?](#quins-tipus-de-datasets-conjunts-de-dades-sofereixen-a-laina-kit)
* [Quines eines ofereix l'Aina Kit per al subministrament de dades de text?](#quines-eines-ofereix-laina-kit-per-al-subministrament-de-dades-de-text)
* [Quines eines ofereix l'Aina Kit per al subministrament de dades de veu?](#quines-eines-ofereix-laina-kit-per-al-subministrament-de-dades-de-veu)
* [Sota quina llicència es publiquen els datasets (conjunts de dades) de l'Aina Kit?](#sota-quina-llicencia-es-publiquen-els-datasets-conjunts-de-dades-de-laina-kit)
* [Hi ha demostradors disponibles a l'Aina Kit?](#hi-ha-demostradors-disponibles-a-laina-kit)
* [Com puc mantenir-me al dia, aclarir dubtes o contribuir al projecte?](#com-puc-mantenir-me-al-dia-aclarir-dubtes-o-contribuir-al-projecte)

***

#### **Els models de l'Aina Kit cobreixen diversos idiomes o només el català?**

La majoria dels models de l'Aina Kit són multilingües, amb un fort suport al català. Per exemple, Salamandra (2B/7B) i ALIA-40B van ser entrenats en **35 idiomes europeus** (incloent-hi el català, el castellà, l'anglès, el francès, etc.). Això els permet comprendre i generar text en múltiples llengües. D'altra banda, alguns models especialitzats se centren únicament en el català o en entorns bilingües/trilingües (català, castellà i anglès) segons la naturalesa de la tasca. En tots els casos, el català té un suport ple gràcies a l'enfocament del projecte AINA en aquest idioma.

***

#### **Quins models de text ofereix l'Aina Kit?**

Els models de text de l'Aina Kit es poden agrupar en diverses famílies principals, cadascuna amb les seves pròpies característiques i casos d'ús. Es poden trobar amb les seves respectives descripcions a la [pàgina de models de text](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-text).

Les famílies de models més rellevants són:

* **Família Salamandra**: És la generació més recent i avançada de LLMs del projecte. Són models multilingües (cobreixen 35 llengües europees) entrenats des de zero al superordinador MareNostrum 5. Estan disponibles en diverses mides i en tres variants: **instruïts** (a punt per fer servir), **fundacionals** (per a desenvolupadors i *fine-tuning*) i **adaptats a tasques específiques**. Són l'opció recomanada per a la majoria dels nous projectes que requereixin capacitats generatives.
* **Família ALIA**: Dins de la mateixa iniciativa de desenvolupament que Salamandra, ALIA-40B és el model de mida més gran, amb 40 mil milions de paràmetres. Comparteix la mateixa arquitectura i dades d'entrenament multilingües, amb un èmfasi especial en les llengües cooficials d'Espanya.
* **Família FLOR**: Són models generatius trilingües (català, castellà, anglès) basats en l'arquitectura Bloom i que van ser reentrenats pel BSC amb un gran corpus de dades. Existeixen versions de diverses mides (p. ex., 6.3B, 1.3B) i instruïdes. És crucial saber que aquests models han estat **oficialment deprecats** i ja no se'n recomana l'ús. Han estat succeïts per la família Salamandra/ALIA, que ofereix un rendiment superior.
* **Família RoBERTa**: Conjunt de models *encoder* basats en l'arquitectura RoBERTa i optimitzats específicament per al català. Útils per a tasques de classificació, NER, QA i generació de representacions semàntiques. A diferència de Salamandra o ALIA, no són models generatius, sinó codificadors bidireccionals que destaquen quan es requereix un processament ràpid i *embeddings* densos o quan es necessita un *backbone* robust per a l'ajustament fi (*fine-tuning*) en català.

***

#### **Quina diferència hi ha entre un model instruït (a punt per fer servir), un model fundacional (per a desenvolupadors i *****fine-tuning*****) i un model adaptat a tasques específiques?**

* **Models Fundacionals**: Un model fundacional, com ara [salamandra-7b](https://huggingface.co/BSC-LT/salamandra-7b) o [ALIA-40B](https://huggingface.co/BSC-LT/ALIA-40b), ha estat entrenat en una tasca molt simple: predir la paraula següent en una seqüència de text a partir d'un corpus massiu. El resultat és un model amb un vast coneixement lingüístic i del món, però que no està dissenyat per interactuar directament amb un usuari o seguir ordres. La seva principal utilitat és servir de "base" sobre la qual els desenvolupadors poden fer un ajustament fi (*fine-tuning*) per a tasques molt especialitzades.
* **Models Instruïts**: Un model instruït, com [salamandra-7b-instruct](https://huggingface.co/BSC-LT/salamandra-7b-instruct), és un model fundacional que ha passat per una segona fase d'entrenament. En aquesta fase, se l'ajusta amb un conjunt de dades constituït per milers d'exemples d'"instruccions" i les "respostes" desitjades (com el *dataset* InstruCAT). Aquest procés ensenya al model a comportar-se com un assistent: a respondre preguntes, a seguir ordres i a mantenir un diàleg coherent. Són els models "a punt per fer servir" per a la creació de xatbots i aplicacions conversacionals.
* **Model adaptat a tasques específiques**: Un model que ha estat ajustat o entrenat específicament per a un domini o funció particular, com el reconeixement d'entitats (NER), la classificació textual, l'anotació morfosintàctica (POS), etc. Sol oferir millors resultats en aquest camp concret, tot i que és menys flexible per a altres tasques.

***

#### **Quin model he de fer servir per al Reconeixement d'Entitats Anomenades (NER) en català?**

* **roberta-base-ca-v2-cased-ner**: Model de reconeixement d'entitats en català basat en el model RoBERTa-base-ca-v2 i adaptat amb el conjunt de dades AnCora-Ca-NER. Disponible en [aquest enllaç](https://huggingface.co/projecte-aina/roberta-base-ca-v2-cased-ner).
* **multiner\_ceil**: Model especialista en català. Model de reconeixement d'entitats en català basat en el model RoBERTa-base-ca-v2 i adaptat amb el conjunt de dades CEIL. Disponible en [aquest enllaç](https://huggingface.co/projecte-aina/multiner_ceil).
* **DEBERTA\_CIEL**: Model de reconeixement d'entitats multilingües (castellà, català i anglès) basat en el model deberta-v3-large i adaptat amb el conjunt de dades CEIL. Disponible en [aquest enllaç](https://huggingface.co/projecte-aina/DEBERTA_CIEL).

La recomanació és la següent:

* Si l'aplicació necessita el màxim rendiment possible i només processarà text en català, **roberta-base-ca-v2-cased-ner** o **multiner\_ceil** són les opcions més adequades.
* Si l'aplicació necessita gestionar text multilingüe dins d'un mateix flux de treball i busca un model unificat per a les tres llengües, **DEBERTA\_CIEL** és l'opció més adequada.

***

#### **Quins *****embeddings***** de paraules ofereix l'Aina Kit?**

* **Catalan CBOW Word Embeddings in Floret**: Model CBOW entrenat amb \~34 GB de text en català. Es proporciona en format Floret (una versió eficient de FastText) per facilitar-ne l'ús en aplicacions de PLN. Disponible en [aquest enllaç](https://zenodo.org/records/7330331).

***

#### **Què és RAG (*****Retrieval-Augmented Generation*****)? L'Aina Kit ofereix models i conjunts de dades per a tasques de RAG?**

En un LLM estàndard, el model genera respostes basant-se únicament en la informació que "va aprendre" durant el seu entrenament. Això té dues limitacions principals: la informació pot estar desactualitzada i el model pot "al·lucinar" o inventar dades si no coneix la resposta. El RAG soluciona això connectant el LLM a una base de coneixement externa (per exemple, la documentació interna d'una empresa, fitxers PDF o articles de notícies recents). Abans de generar una resposta, el sistema primer recupera els documents més rellevants d'aquesta base de coneixement i, després, els proporciona al LLM com a context perquè generi una resposta precisa i fonamentada en aquestes dades.

Sí, els models instruïts de l'Aina Kit (com **Salamandra-7B-instructed** i **Salamandra-2B-instructed**) són capaços de realitzar fluxos RAG per respondre preguntes basant-se en contextos externs. Es poden trobar a la [pàgina de models de text](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-text).

A més, està disponible el *dataset* **RAG\_Multilingual**, un conjunt de dades que conté més de 56.000 exemples de preguntes, contextos i respostes en català, castellà i anglès, dissenyat explícitament per entrenar i avaluar sistemes RAG. Es pot trobar en [aquest enllaç](https://huggingface.co/datasets/projecte-aina/RAG_Multilingual).

***

#### **Quins models de veu (parla) ofereix l'Aina Kit?**

L'Aina Kit ofereix models d'avantguarda per a les dues tasques fonamentals de la tecnologia de la parla:

* **Síntesi de Veu (*****Text-to-Speech*****, TTS)**: Models que converteixen text escrit en àudio parlat.
* **Reconeixement Automàtic de la Parla (*****Automatic Speech Recognition*****, ASR)**: Models que transcriuen àudio parlat a text escrit.

Els models de veu de l'Aina Kit i les seves descripcions es poden trobar a la [pàgina de models de veu](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-parla).

***

#### **Quina és la diferència entre els models de text i els models de traducció automàtica?**

Els models de text de l'Aina Kit són models de llenguatge general capaços de generar, comprendre i manipular text en diferents idiomes i contextos, mentre que els models de traducció automàtica estan específicament dissenyats per convertir text d'un idioma a un altre amb alta fidelitat i precisió. Per tant, la diferència principal és que els primers són versàtils i útils per a tasques com la redacció, el resum o el diàleg, mentre que els segons se centren exclusivament en la tasca de traduir de manera eficient i controlada.

Els models de traducció automàtica i les seves descripcions es poden trobar a la [pàgina de models de traducció automàtica](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-traduccio-automatica).

***

#### **Els models de l'Aina Kit estan disponibles amb l'API?**

Per ara, l'Aina Kit no ofereix els seus models mitjançant una API pròpia: els publica com a repositoris a Hugging Face juntament amb les seves *model cards*, perquè qualsevol pugui desplegar-los fent servir *frameworks* com Transformers, FastAPI o Gradio, o utilitzar-los com a *endpoints* en diverses plataformes, incloses la pròpia Hugging Face Inference Endpoints, Amazon Web Services, Azure, etc.

***

#### **Com puc començar a utilitzar i provar els models de l'Aina Kit de manera local o per a prototips?**

Per utilitzar els models de l'Aina Kit existeixen diverses opcions segons les necessitats de l'usuari:

* Alguns models de l'Aina Kit estan disponibles en un [*Space* de demostració a Hugging Face (ChatUI)](https://huggingface.co/spaces/BSC-LT/ChatUI), per a proves ràpides d'inferència.
* **Instal·lació local amb codi Python**: Descarregar els pesos des de Hugging Face i carregar-los amb la biblioteca Transformers. Cal crear un entorn virtual, instal·lar les llibreries clau com *torch* i *transformers* i, després, carregar el model. Hi ha exemples de codi a les *model cards* de cada model específic.

* **Softwares especialitzats**: Eines com [Ollama](https://ollama.com/) i [LM Studio](https://lmstudio.ai/) permeten executar models localment de forma més *user-friendly*, sempre que el model estigui disponible en format GGUF (no tots els models de l'Aina Kit estan en aquest format per defecte, però és possible fer la conversió manual utilitzant eines com llama.cpp).
* ***Pipelines***** i *****notebooks***** d'exemple**: A Hugging Face, a l'opció “Use this model”, es proporcionen fragments de codi a punt i exemples pràctics per utilitzar els models a través de *notebooks* de Google Colab i Kaggle per facilitar les primeres proves.

***

#### **Com desplegar els models de l'Aina Kit en producció?**

Un cop escollit el model, existeixen diverses opcions per al seu desplegament:

* **Hugging Face Inference Endpoints**: Disponible a la pàgina del model a Hugging Face, a través del botó “Deploy”. Es crea un *endpoint* directament des de la pàgina del model, seleccionant el proveïdor i el tipus d'instància més adequats. És possible optimitzar l'ús de recursos activant opcions com l'escalat automàtic o la quantització. Aquesta opció és ideal per a prototips i aplicacions de volum mitjà.

* **Amazon Sagemaker**: Disponible a la pàgina del model a Hugging Face, a través del botó “Deploy”. S'instancia un objecte HuggingFaceModel, es defineix la variable HF\_MODEL\_ID i s'invoca *deploy*. Sagemaker aixeca un *endpoint* HTTPS gestionat que escala sota demanda en instàncies de GPU.
* **Proveïdors *****Cloud*** (AWS, Google Cloud, Azure, etc.): Ofereixen serveis d'inferència de ML que permeten desplegar models. S'han de seguir els procediments estàndard de cada plataforma per a la creació d'*endpoints* d'inferència.
* **Infraestructura pròpia**: Per a casos que requereixen màxim control, es poden desplegar en servidors propis utilitzant *frameworks* com FastAPI, Flask o serveis com TorchServe. També es pot utilitzar el contenidor oficial Text-Generation-Inference (TGI) de Hugging Face per facilitar el desplegament i la gestió de càrrega. Aquesta opció ofereix més control però requereix la gestió completa de la infraestructura.

Cada model compta amb una *model card* a la seva pàgina corresponent de Hugging Face amb instruccions detallades per desplegar-lo pas a pas. Els enllaços a les *model cards* de Hugging Face estan disponibles a:

* [Pàgina de models de text](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-text)
* [Pàgina de models de veu](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-parla)
* [Pàgina de models de traducció automàtica](https://langtech-bsc.gitbook.io/aina-kit/models/models-de-traduccio-automatica)

***

#### **Puc fer *****fine-tuning***** dels models de l'Aina Kit per a casos d'ús propis?**

Es pot realitzar *fine-tuning* dels models de l'Aina Kit sempre que es consulti la llicència específica de cada model. Aquells publicats sota llicències permissives com Apache 2.0 permeten modificacions i ús comercial, sempre que es mantinguin els avisos corresponents i la llicència original. Els models amb llicència CC-BY requereixen atribució; els models amb CC-BY-SA exigeixen que les modificacions es comparteixin sota la mateixa llicència; els models amb CC-BY-NC no poden ser utilitzats amb finalitats comercials, i en el cas de models sense llicència explícita, no es concedeix permís d'ús.

***

#### **Quan he de fer *****fine-tuning***** dels meus models?**

L'ajustament fi (*fine-tuning*) és una tècnica avançada i, tot i que és molt potent, no sempre és necessària. De fet, la majoria dels problemes de negoci i casos d'ús es poden resoldre de manera més ràpida, econòmica i eficient amb altres tècniques:

* **Enginyeria d'Instruccions (*****Prompt Engineering*****)**: Consisteix en el disseny acurat de les instruccions (el "prompt") que rep el model. Sovint, un canvi en la formulació de la pregunta pot transformar completament la qualitat de la resposta. Aquesta tècnica també inclou la provisió d'exemples directament al *prompt*, un mètode conegut com a *Few-Shot Learning*, en què es mostren al model parells de "pregunta-resposta" per il·lustrar el resultat esperat, o *Chain-of-Thought*, que ensenya al model quins passos seguir per arribar a la resposta. Els seus principals avantatges resideixen en el fet que és una tècnica ràpida, de baix cost i flexible, que no requereix la preparació d'un conjunt de dades d'entrenament.
* **Generació Augmentada per Recuperació (RAG - *****Retrieval-Augmented Generation*****)**: Una solució ideal quan es requereix que el model respongui basant-se en informació específica i actualitzada que no forma part del seu coneixement original. Es connecta el model a una base de dades externa, com una col·lecció de documents d'una empresa o manuals de producte. En rebre una consulta, un sistema de cerca ("Retriever") localitza els fragments de text més rellevants d'aquesta base de dades, i aquests fragments s'injecten al *prompt* juntament amb la pregunta original, de manera que el model pugui generar una resposta fonamentada en aquest context específic. Aquest enfocament redueix la probabilitat d'"al·lucinacions" (respostes inventades), permet que la base de coneixement es mantingui actualitzada sense reentrenar el model i facilita la citació de fonts, la qual cosa augmenta la confiança en la resposta.

L'ajustament fi (*fine-tuning*) s'hauria de considerar només quan aquestes tècniques no siguin suficients i sigui necessari que el model adquireixi un comportament o coneixement fonamentalment nou.

***

#### **Com puc fer l'ajustament fi (*****fine-tuning*****) d'un model de l'Aina Kit a les meves dades específiques?**

L'ajustament fi (*fine-tuning*) és el procés mitjançant el qual s'especialitza un model pre-entrenat per a una tasca o un domini concret (per exemple, un xatbot d'atenció al client d'una empresa). A continuació, es descriuen els mètodes principals per dur-lo a terme:

**Low-code/no-code**:

* **Hugging Face AutoTrain**: Disponible a la pàgina del model a Hugging Face, a través del botó “Train → AutoTrain”. És una solució que facilita la càrrega d'un conjunt de dades per entrenar un model de forma automàtica, delegant la gestió de la infraestructura. És el mètode més recomanable en la majoria dels casos.
* **Amazon SageMaker**: Exemple de codi disponible a la pàgina del model a Hugging Face, a través del botó “Train → Amazon SageMaker”. Requereix un compte propi d'AWS i és recomanable per a projectes empresarials que necessitin major control i personalització.

**Programàtic**:

* ***Scripts***** de Hugging Face**: La biblioteca *transformers* proporciona la classe *Trainer* i els exemples clàssics (run\_clm.py, run\_mlm.py, etc.) l'empren directament, la qual cosa simplifica el procés d'ajustament fi. El procediment requereix la preparació d'un conjunt de dades i la configuració dels arguments d'entrenament.
* **Optimització amb PEFT (*****Parameter-Efficient Fine-Tuning*****)**: En lloc d'entrenar els milers de milions de paràmetres del model complet (la qual cosa requereix una gran quantitat de memòria de GPU), PEFT congela el model original i entrena únicament un petit nombre de paràmetres addicionals en "capes adaptadores". La tècnica més popular és **LoRA** (*Low-Rank Adaptation*). Una versió encara més optimitzada, **QLoRA**, utilitza la quantització per reduir encara més els requisits de memòria. Amb PEFT, és possible realitzar l'ajustament fi de models molt grans en GPU de consum, de manera que es democratitza l'accés a aquesta tecnologia.

No obstant això, l'ajustament fi no sempre és necessari o la millor alternativa per adaptar un model, i s'hauria de considerar només quan tècniques com l'Enginyeria d'Instruccions o RAG no siguin suficients.

***

#### **Els models de l'Aina Kit suporten "*****function calling*****" o “*****tool use*****”?**

Els models instruïts de l'Aina Kit no disposen, en la seva versió actual, d'una API nativa de *function calling* o *tool use* integrada en la seva arquitectura, com sí que ofereixen alguns models comercials. Aquesta funcionalitat està en desenvolupament actiu per part de l'equip del BSC.

No obstant això, l'absència d'una API nativa no impedeix la implementació de fluxos de treball d'agents. És possible implementar-ho de forma manual. Aquest enfocament atorga al desenvolupador un control total sobre el procés.

***

#### **Sota quina llicència es publiquen els models de l'Aina Kit?**

La majoria dels models de l'Aina Kit es publiquen sota la **llicència Apache 2.0**, una llicència lliure i permissiva que permet el seu ús, modificació i distribució amb poques restriccions, fins i tot per a finalitats comercials.

No obstant això, alguns models concrets es distribueixen amb llicències diferents que poden exigir atribució o prohibir-ne l'ús comercial, com els models de veu Matxa-TTS, disponibles **només per a ús no comercial**. En cas de requerir un altre tipus d'ús o integració, es recomana contactar amb l'equip responsable del projecte per tal de facilitar l'accés adequat als recursos de l'Aina Kit.

La llicència aplicable a un model concret pot ser consultada a la [pàgina de llicències dels models](https://langtech-bsc.gitbook.io/aina-kit/models/llicencies-dels-models).

***

#### **Què implica l'ús d'un model amb la llicència Apache 2.0?**

La llicència Apache 2.0 és una llicència de programari de codi obert permissiva que concedeix drets amplis i perpetus per a l'ús, la modificació, la distribució i el subllicenciament del model per a qualsevol propòsit, inclòs el comercial, sense requerir el pagament de regalies. Una característica fonamental d'aquesta llicència és la concessió explícita de drets de patent per part dels contribuïdors sobre les seves aportacions, la qual cosa protegeix l'usuari davant de possibles reclamacions per infracció de patents relacionades amb aquestes contribucions.

El llicenciatari està obligat a conservar els avisos de drets d'autor i el text de la llicència en les distribucions del programari o model. Si es realitzen modificacions, s'ha d'incloure una notificació que indiqui els canvis efectuats. A diferència de les llicències de tipus *copyleft*, l'Apache 2.0 no exigeix que les obres derivades es distribueixin sota els mateixos termes ni que se'n publiqui el codi font, fet que permet que les modificacions i treballs derivats puguin mantenir-se com a programari propietari.

***

#### **Quin maquinari és necessari per utilitzar els models de l'Aina Kit?**

Els requisits de maquinari, especialment la memòria de vídeo (VRAM) de la GPU, depenen críticament de la mida del model i de la tasca a realitzar.

Per determinar la memòria de vídeo necessària, s'ha de comprovar la mida del model que es desitja utilitzar i la precisió amb la qual s'executarà. Cada paràmetre ocupa aproximadament 4 bytes en precisió completa (FP32), 2 bytes en FP16, una mica més d'1 byte en INT8 i al voltant de 0,5 bytes en els formats quantitzats de 4 bits. Per exemple, Salamandra-7B compta amb \~7,8 mil milions de paràmetres: en FP16 requereix al voltant de 14–16 GB de VRAM, en INT8 aproximadament 10 GB i en 4-bit pot reduir-se a \~5 GB, de manera que permet la seva execució en targetes de 8 GB, si les seqüències no són massa llargues.

Una pràctica habitual consisteix a sumar la RAM del sistema i la VRAM de la GPU, seleccionar un fitxer de pesos (GGUF, Safetensors, etc.) que sigui un o dos gigabytes menor que aquesta suma i assegurar-se que la seqüència d'entrada no causi un augment excessiu de la memòria utilitzada per a la KV-cache. D'aquesta manera, es garanteix la càrrega correcta del model i el seu funcionament sense errors de memòria insuficient.

Per a tasques menys exigents, com la síntesi de veu o la transcripció fonètica, els models són més lleugers i poden executar-se amb una GPU de 4–6 GB o, fins i tot, només amb CPU i 8–12 GB de RAM, tot i que l'ús de GPU millora els temps de resposta.

Consultant la mida exacta del model a la *model card* del model específic a Hugging Face i aplicant el càlcul de bytes per paràmetre, és possible estimar amb precisió els requisits de maquinari per a cada cas.

També és possible utilitzar la següent [demo a Hugging Face](https://huggingface.co/spaces/Vokturz/can-it-run-llm) per calcular els recursos necessaris.

***

#### **Quins tipus de *****datasets***** (conjunts de dades) s'ofereixen a l'Aina Kit?**

L'Aina Kit ofereix una varietat de conjunts de dades (*datasets*) per a l'entrenament i l'avaluació de models d'intel·ligència artificial en llengua catalana. Aquests es divideixen en tres categories principals:

* Per a **models de text**, l'Aina Kit proporciona des de corpus massius amb milers de milions de paraules fins a col·leccions cuidades específicament per a l'ajustament fi (*fine-tuning*) i l'avaluació de models de text. Aquestes dades cobreixen una àmplia gamma de tasques com la classificació de textos, l'anàlisi de sentiments, la detecció d'emocions, la resposta a preguntes, el resum de textos i la detecció de llenguatge abusiu, entre altres. A més, s'inclouen conjunts de dades dissenyats per instruir i avaluar models de llenguatge. Estan disponibles a la [pàgina de datasets de text](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-i-eines-per-a-models-de-text).
* Per a **models de veu**, l'Aina Kit ofereix diversos corpus de parla, fonamentals per a l'entrenament de sistemes de reconeixement (ASR) i de síntesi de veu (TTS). Es posen a disposició corpus de parla sense i amb transcripció per a reconeixement automàtic, enregistraments multidialectals i multigènere, bancs de proves d'accents, registres parlamentaris i televisius, corpus depurats per a síntesi i conjunts amb transcripció fonètica. Estan disponibles a la [pàgina de datasets de veu](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-i-eines-per-a-models-de-veu).
* Per a **models de traducció automàtica**, l'Aina Kit subministra grans corpus paral·lels “català-altres llengües” destinats a l'entrenament de sistemes i, de forma complementària, col·leccions més reduïdes i de domini que serveixen per adaptar i avaluar els models, i que cobreixen parells com català-anglès, català-castellà, català-francès, català-portuguès, català-italià o català-xinès, entre d'altres. Estan disponibles a la [pàgina de datasets de traducció automàtica](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-per-a-la-traduccio-automatica).

***

#### **Quines eines ofereix l'Aina Kit per al subministrament de dades de text?**

L'Aina Kit proporciona diverses eines per automatitzar l'adquisició i actualització de dades textuals en català. Inclou, per exemple, un extractor de textos de la Viquipèdia que permet obtenir grans volums de documents en diferents llengües, una *pipeline* automatitzada per processar dades obertes del Diari Oficial de la Generalitat de Catalunya (DOGC) i un anonimitzador per garantir la privacitat de dades sensibles d'acord amb el GDPR.

Els enllaços a cada eina estan disponibles a la [pàgina de datasets i eines de text](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-i-eines-per-a-models-de-text).

***

#### **Quines eines ofereix l'Aina Kit per al subministrament de dades de veu?**

L'Aina Kit inclou dues eines per a la creació de corpus de veu alineats amb les seves transcripcions:

* **Datapipe**: Eina desenvolupada per generar un corpus de la parla alineat entre enregistraments de diverses fonts (YouTube, parlaments autonòmics, etc.) i les seves transcripcions i/o subtítols.
* **Found speech pipeline**: Eina desenvolupada per generar un corpus de la parla alineat entre enregistraments de YouTube i dels diferents parlaments d'autonomies d'Espanya i les seves transcripcions i/o subtítols.

Els enllaços a cada eina estan disponibles a la [pàgina de datasets i eines de veu](https://langtech-bsc.gitbook.io/aina-kit/datasets/dades-i-eines-per-a-models-de-veu).

***

#### **Sota quina llicència es publiquen els *****datasets***** (conjunts de dades) de l'Aina Kit?**

Els conjunts de dades (*datasets*) es publiquen sota diverses llicències Creative Commons (CC).

La llicència aplicable a un conjunt de dades concret pot ser consultada a la [pàgina de llicències dels datasets](https://langtech-bsc.gitbook.io/aina-kit/llicencies-dels-datasets).

***

#### **Hi ha demostradors disponibles a l'Aina Kit?**

L'Aina Kit disposa de diversos demostradors a Hugging Face Spaces que permeten provar diferents tecnologies lingüístiques a través d'una API gratuïta. Entre aquests serveis es troben un model de traducció automàtica amb suport per a múltiples idiomes i un sistema de xat per conversar amb alguns dels nostres models. Addicionalment, s'ofereixen eines específiques per al català, com un sistema de síntesi de veu amb múltiples parlants, una aplicació per a la transcripció fonètica i un classificador de models de text a veu.

En el cas del [sistema de xat (ChatUI)](https://huggingface.co/spaces/BSC-LT/ChatUI), hi ha disponibles diversos models, com Salamandra-7b-instructed, models amb funció de *function calling*, etc. El sistema s'apaga automàticament si no registra activitat durant molt de temps. Quan un usuari envia una consulta a ChatUI i el model corresponent no està actiu, aquest s'inicia automàticament, la qual cosa pot trigar entre 5 i 10 minuts. Només s'inicia el model associat a la conversa activa en aquell moment, tot i que és possible seleccionar qualsevol model disponible.

Els enllaços a cada demostrador estan disponibles a la [pàgina de demostradors](https://langtech-bsc.gitbook.io/aina-kit/demostradors/a-spaces-de-hugging-face).

***

#### **Com puc mantenir-me al dia, aclarir dubtes o contribuir al projecte?**

El projecte Aina es troba en constant evolució. Per a tots aquells interessats a seguir de prop el seu desenvolupament, resoldre dubtes o fins i tot col·laborar-hi activament, existeixen diverses plataformes i canals de comunicació. A continuació, estan disponibles els enllaços oficials per no perdre cap novetat i formar part d'aquesta comunitat:

* Sistema RAG entrenat amb dades dels models i conjunts de dades de l'Aina Kit (en breu)
* [Canal de Discord per a la comunitat](https://discord.gg/twy3GnBCaY)
* [Pàgina del BSC a Hugging Face](https://huggingface.co/BSC-LT)
* [Pàgina del Projecte Aina a Hugging Face](https://huggingface.co/projecte-aina)
* [Repositori del Projecte Aina a GitHub](https://github.com/projecte-aina)

# MTUOC

MTUOC és un projecte dels Estudis d’Arts i Humanitats de la Universitat Oberta de Catalunya que té com a objectiu principal facilitar el entrenament, ús i integració de sistemes de traducció automàtica.

El projecte és compatible amb tots els [models de traducció ](https://huggingface.co/collections/projecte-aina/mt-models-655e154668c6dd132159081c)entrenats per el Projecte AINA.

MTUOC ofereix plugins per diversos entorns de traducción:

* TRADOS Studio:
* OmegaT:

***

# A Spaces de Hugging Face

Dins de Hugging Face Spaces s’han obert serveis amb una API gratuïta (des de python, javascript o curl) amb què es poden fer proves.

* Sistema de xat per interactuar amb els models del Aina Kit:

* Models de traducció automàtica amb diversitat d’idiomes:

* Síntesi de la parla (multiparlant) en català

* Transcripció fonètica en català️:

* Classificació de models de TTS en català:

# Altres demos

Altres demos creades utilitzant els models del kit

* [Sistema RAG d’exemple funcionant localment al Google Colab utilitzant una versió quantitzada del model Salamadra-7b-instruct](https://colab.research.google.com/drive/11UTLRmhtKgxE7FuccHXXlMoeikNVlrtH?usp=sharing)

