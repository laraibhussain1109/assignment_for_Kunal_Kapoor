# Important - Laraib's chatbot app uses the HF key
**you can get this key by visiting huggingface.co then go to access tokens and create an access token with all the necessary permissions.**
**The model name should be correctly selected and only the model with the highest free token should be used**
**use .env(HF_API_TOKEN) and place the key inside of it or you can simply paste the key in the app's side nav**

# Usage
**run in terminal 'pip install -r requirements.txt'**
**then in the terminal write 'streamlit run chatbot.py'**

## Features
- **Secure Token Handling**
- **Chat Interface**
- **Configurable Settings**
- **Robust API Calls**


### Dev Journey
- firstly, I googled about huggingface and openai's apis and checked thoroughly which one allows me more token.
- Secondly, I read the documentations to understand how actually the model works and what are the functions and methods are present inside of the library which I will be using.
- My inital approch was openAI's GPT turbo 3.5 which I thought was free but it wasn't and they rate limited my requests.
- To overcome the situation I turned to huggingface where I found a model by the name deepseekv3.2 which was free and worked perfectly for me.
- I used it to create a streamlit interface and the app worked well.

### for more details about my robotics and other AI models kindly visit
https://laraibhussain1109.pythonanywhere.com