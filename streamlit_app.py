import streamlit as st
from snowflake.snowpark.context import get_active_session
import re
from datetime import date, datetime
import time
import json
from snowflake.core import Root
from snowflake.snowpark.functions import col
import pytz

#####################################################################################
# Start Snowflake session
session = get_active_session()
root = Root(session)
today_str = date.today().strftime("%B %d, %Y")

# page_bg = """
# <style>
# .stApp {
#     background: linear-gradient(to right, #ff4d4d, #990000);
#     color: white;
# }
# </style>
# """
# st.markdown(page_bg, unsafe_allow_html=True)

#####################################################################################
# --- Initialize session state ---
if "page" not in st.session_state:
    st.session_state.page = "home"
if "username" not in st.session_state:
    st.session_state.username = ""
if "epf" not in st.session_state:
    st.session_state.epf = ""
if "firstname" not in st.session_state:
    st.session_state.firstname = ""
if "lastname" not in st.session_state:
    st.session_state.lastname = ""
if "greeting" not in st.session_state:
    st.session_state.greeting = ""

# --- Function to get greeting based on current time ---
def get_greeting():
    tz = pytz.timezone("Asia/Colombo")
    now = datetime.now(tz)
    hour = now.hour

    if hour < 12:
        return "Good Morning"
    elif 12 <= hour < 17:
        return "Good Afternoon"
    else:
        return "Good Evening"
        
# --- Function for login setup ---
def login():
    input_username = st.session_state.input_username.strip()
    input_epf = st.session_state.input_epf.strip()

    # --- Basic validation ---
    if not input_username:
        st.error("⚠️ Please enter your Username")
        return
    if not input_epf:
        st.error("⚠️ Please enter your EPF Number")
        return

    try:
        # --- Query Snowflake for username and EPF ---
        df = session.sql(f"""
            SELECT FIRSTNAME, LASTNAME, EPFNUMBER
            FROM PRD_DWH.CUR_ECL_USM.APPLICATIONUSER
            WHERE USERNAME = '{input_username}'
        """).to_pandas()

        # --- Username not found ---
        if df.empty:
            st.error("❌ Invalid username. Please try again.")
            return

        # --- Validate EPF number ---
        stored_epf = str(df.iloc[0]["EPFNUMBER"]).strip()
        if stored_epf != input_epf:
            st.error("❌ Incorrect EPF Number. Please check and try again.")
            return

        # --- If both correct, proceed ---
        st.session_state.username = input_username
        st.session_state.epf = input_epf
        st.session_state.firstname = df.iloc[0]["FIRSTNAME"]
        st.session_state.lastname = df.iloc[0]["LASTNAME"]
        st.session_state.greeting = get_greeting()
        st.session_state.page = "app_selection"

    except Exception as e:
        st.error(f"⚠️ Error checking credentials: {e}")


#####################################################################################
# --- Home Page ---
if st.session_state.page == "home":
    col1, col2 = st.columns([1, 5])
    with col1:
        st.image("LBF_logo_red.png", width=100)
    
    with col2:
        st.header("🤖 CREDA")

    st.markdown(
    "<h5 style='margin-top: 0;'>🚀 Welcome to CREDA - Your Credit Assistant at LB Finance PLC</h5>", 
    unsafe_allow_html=True)

    st.subheader("🔐 User Login")
    st.text_input("Enter your Username", key="input_username")
    st.text_input("Enter your EPF Number", key="input_epf")
    st.button("Login to Chatbot Hub", on_click=login)

#####################################################################################
# --- App Selection Page ---
elif st.session_state.page == "app_selection":
    col1, col2 = st.columns([1, 5])
    with col1:
        st.image("LBF_logo_red.png", width=100)
    with col2:
        greeting = st.session_state.get("greeting", get_greeting())
        #st.subheader(f"{greeting}, {st.session_state.firstname} {st.session_state.lastname} ({st.session_state.epf})")
        st.subheader(f"{greeting}, {st.session_state.firstname} {st.session_state.lastname}")

    
    st.subheader("🤖 Meet CREDA - Your Credit Assistant")

    st.write("")
    st.write("")
    st.write("")
    st.write("")

    st.markdown(
    "<h5 style='margin-top: 0;'>Select the Service to Proceed:</h5>", 
    unsafe_allow_html=True)

    if st.button("💳 Customer Credit Facility Assistant"):
        st.session_state.page = "llm_cred_bsp"
    if st.button("🚗 Vehicle Model Insights"):
        st.session_state.page = "llm_cred_vehicle_stats"
    if st.button("🏢 Stakeholder Lookup"):
        st.session_state.page = "llm_cred_entity_lookup"
    if st.button("📊 Region/District Facility Insights"):
        st.session_state.page = "llm_region_distict"


#####################################################################################
# ---------------------------------------- LLM_CRED_BSP chatbot page ----------------------------------------
elif st.session_state.page == "llm_cred_bsp":
    #st.header("LLM_CRED_BSP - Customer Credit Facility Chatbot")

    # ----------------------------------------
    # Utility Functions
    def is_nic(identifier):
        return re.match(r"^\d{9}[VXvx]$|^\d{12}$", identifier)
    
    def is_facility_number(identifier):
        return re.match(r"^[A-Z]{2,4}\d+[A-Z\d]*$", identifier, re.IGNORECASE)
    
    
    
    # ----------------------------------------
    def fetch_customer_data_by_name_cortex(name_query):
        from snowflake.core import Root
    
        root = Root(session)
        cortex_service = (
            root.databases["STREAMLIT_APPS"]
                .schemas["STREAMLIT_LLM"]
                .cortex_search_services["V4_BSP_CRED_DETAILS_LLM"]
        )
    
        results = cortex_service.search(
            name_query,
            columns=[
                "FULLNAME", "TITLE", "GENDER", "NICNUMBER", "DATEOFBIRTH", "CITY", 
                "FACILITYNUMBER", "GRANTDATE", "PRODUCTNAME", "FACILITYAMOUNT", "LOANSTATUS", "RATE", "EQUIPMENTTYPE",
                "VALUATIONAMOUNT", "MODEL", "MAKE", "YEAROFMAKE", "COLOR", "FUALTYPE", "CYLNDERCAPACITY", "VEHICLEREGNO",     ##Changed-Add Vehicle Registration Number
                "AVERAGENUMBEROFDAYSINARREARS", "CURRENTNUMBEROFDAYSINARREARS", "MAXIMUMNUMBEROFDAYSINARREARS", "NUMBEROFRENTALS", "ISNPLFACILITY"
            ],
            limit=1
        ).results
    
        if not results:
            return None
    
        # Convert the result (a dict) to a single-row DataFrame to keep it compatible
        import pandas as pd
        return pd.DataFrame([results[0]])
    
    
    # ----------------------------------------
    def fetch_customer_data(identifier):
        # Check if it's a NIC
        if re.match(r"^\d{9}[VXvx]$|^\d{12}$", identifier):
            query = f"""
                SELECT *
                FROM STREAMLIT_APPS.STREAMLIT_LLM.V2_BUSINESSPARTNER_WITH_CREDITFACILITIES
                WHERE NICNUMBER = '{identifier}'
            """
            result = session.sql(query).to_pandas()
    
        # Check if it's a Facility Number
        elif re.match(r"^[A-Z]{2,4}\d+[A-Z\d]*$", identifier, re.IGNORECASE):
            query = f"""
                SELECT *
                FROM STREAMLIT_APPS.STREAMLIT_LLM.V2_BUSINESSPARTNER_WITH_CREDITFACILITIES
                WHERE TRIM(UPPER(FACILITYNUMBER)) = TRIM(UPPER('{identifier}'))
            """
            result = session.sql(query).to_pandas()
    
    
        # Else treat it as a possible name
        else:
            result = fetch_customer_data_by_name_cortex(identifier)
    
    
        return result if result is not None and not result.empty else None

    
    
    # ----------------------------------------
    # Cortex Calls
    def dataframe_to_text(df, max_rows=5):
        lines = []
        for i, row in df.head(max_rows).iterrows():
            # row_data = ', '.join(f"{col}: {val}" for col, val in row.dropna().items())
    
            #### Changed
            row_data = ', '.join(
                  f"{col}: {val}"
                  for col, val in row.dropna().items()
                  if str(val).strip().upper() not in {"NA", "N/A", "NULL"," "}
    )
            
            lines.append(f"Row {i+1}: {row_data}")
        return '\n'.join(lines)
       
    
    
    # ----------------------------------------
    def call_cortex_with_context(customer_id, user_prompt, chat_history):
        customer_data = fetch_customer_data(customer_id)
        if customer_data is None:
            return f"No customer found with ID {customer_id}."
    
        context = dataframe_to_text(customer_data)
        history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history])
    
        prompt = f"""
        You are a helpful assistant. Today’s date is {today_str}.
        Use the customer data and do not mention field names or explain where the information came from.
        If the user is asking about a **facility number**, give a detailed and structured description of that facility — including facility number, status, amount, grant date, type, vehicle registration number->(VEHICLEREGNO), city, average, current & maximum number of days in arrears, is this loan non performed(NPL) at any time if it is true else it not a non performed loan at any time and any other important fields.
        If the user is asking about **credit facilities** or **credit facility**, check whether the customer has any granted credit facilities. 
        - If the **facility number** or relevant fields are **NULL**, respond that the customer does not have any granted credit facilities. If **NULL** word not mentioned 
        - Otherwise, give a detailed and structured description of the facilities.
        If the user is asking about a **customer** (e.g., by name, by NIC number), give a detailed and structured description of that customer — always include the **NIC Number**, full name, gender, marital status, DOB, occupation, city, basic facility details, and any other important fields.
        If multiple customers match the name, prioritize the one with the **most exact match** to the user’s input.
        Use natural language and organize your answer clearly.
        Answer in a concise, helpful, human-like way.
    
        Customer Data:
        {context}
    
        Chat History:
        {history_text}
    
        Current Question:
        {user_prompt}
        """
    
        return call_cortex_prompt(prompt)
    
    
    
    # ----------------------------------------
    def call_cortex(prompt, chat_history):
        history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history])
        full_prompt = f"""
        You are a helpful assistant. Today’s date is {today_str}.
        Use the chat history below to provide context for the current question.
        Answer concisely and in a human-like way.
    
        Chat History:
        {history_text}
    
        Current Question:
        {prompt}
        """
        return call_cortex_prompt(full_prompt)
    
    
    
    # ----------------------------------------
    def call_cortex_prompt(full_prompt):
        payload = {
            "prompt": full_prompt,
            "temperature": 0.7,
            "max_tokens": 512
        }
        safe_json = json.dumps(payload).replace("'", "\\u0027")
        cortex_query = f"""
            SELECT SNOWFLAKE.CORTEX.COMPLETE(
                'llama3.1-70b',
                '{safe_json}'
            ) AS response;
        """
        df = session.sql(cortex_query).collect()
        return df[0]['RESPONSE']
    
    
    # ----------------------------------------
    # Simulate Streaming
    def simulate_streaming_response(response):
        for word in response.split():
            yield word + " "
            time.sleep(0.03)
    
    
    # ----------------------------------------
    # Streamlit State Initialization
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi there! How can I help you today? I can look up customer information or answer other questions you might have."}
        ]
    
    if "current_customer_id" not in st.session_state:
        st.session_state.current_customer_id = None
    
    
    
    # ----------------------------------------
    # UI Setup
    st.title('💳 Customer Credit Facility Assistant ')
    
    # Show chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    
    
    
    # ----------------------------------------
    # User input
    
    # User input box
    prompt = st.chat_input("Ask a question... (e.g., Tell me about facility number VV2310HOF05268)")
    
    
    
    
    if prompt:
        # Add user message to history
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Try to extract NIC number
        nic_match = re.search(r"\b\d{9}[VXvx]|\d{12}\b", prompt)
    
        # Try to extract facility number (e.g., FD2410HOF28128, HPB123456)
        facility_match = re.search(r"\b[A-Z]{2,4}\d+[A-Z\d]*\b", prompt, re.IGNORECASE)
    
    
        # Try to extract name from patterns like "Who is Avishka Sirisena"
        name_match = re.search(
        r"(?:who is|who's|show me|find|lookup|tell me about|customer|name|facility number|nic)\s+(?:mr\.?|mrs\.?|ms\.?|miss|mr|mrs|dr|dr\.?\s+)?(.*)",
        prompt,
        re.IGNORECASE
    )
    
    
        identifier = None
    
        # Check for pronouns referring to the last identified customer
        if any(pronoun in prompt.lower() for pronoun in ["his", "her", "their"]):
            if st.session_state.current_customer_id:
                identifier = st.session_state.current_customer_id
    
        # Explicit identification checks
        if not identifier:
            if nic_match:
                identifier = nic_match.group(0)
            elif facility_match:
                identifier = facility_match.group(0)
            elif name_match:
                possible_name = name_match.group(1).strip().rstrip("?.")
                if len(possible_name.split()) >= 2:
                    identifier = possible_name
    
        
        # Call the appropriate model
        if identifier:
            st.session_state.current_customer_id = identifier  #---Fixed Save latest resolved customer
            response = call_cortex_with_context(
                identifier,
                prompt,
                st.session_state.messages[-5:]
            )
    
        else:
            # Try to infer if the prompt is asking about a customer (using soft keywords)
            keywords = ["nic", "facility", "customer", "client", "loan", "credit", "name"]
            if any(word in prompt.lower() for word in keywords):
                # fallback: treat as name if prompt looks like a name
                trimmed_prompt = prompt.strip().rstrip("?.")
                if len(trimmed_prompt.split()) >= 2 and not is_nic(trimmed_prompt) and not is_facility_number(trimmed_prompt):
                    identifier = trimmed_prompt
                    response = call_cortex_with_context(
                        identifier,
                        prompt,
                        st.session_state.messages[-5:]
                    )
                else:
                    # fallback to general Q&A
                    response = call_cortex(
                        prompt,
                        st.session_state.messages[-5:]
                    )
            else:
                # It's a general knowledge question — not related to customers
                response = call_cortex(
                    prompt,
                    st.session_state.messages[-5:]
                )
    
    
    
        # Show user message (on right side)
        with st.chat_message("user"):
            st.markdown(prompt)
    
        # Show assistant message (on left side) streaming
        with st.chat_message("assistant"):
            streamed_response = st.write_stream(simulate_streaming_response(response))
    
        # Add assistant message to chat history
        st.session_state.messages.append({"role": "assistant", "content": streamed_response})
    
    
    
    # ----------------------------------------
    # Clear Conversation Button
    if st.button("Clear Conversation"):
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi there! How can I help you today? I can look up customer information or answer other questions you might have."}
        ]
        st.session_state.current_customer_id = None
        st.rerun()


    
    # ----------------------------------------
    st.button("Back to App Selection", on_click=lambda: st.session_state.update({"page": "app_selection"}))



#####################################################################################
# ---------------------------------------- LLM_CRED_VEHICLE_STATS chatbot page ----------------------------------------
elif st.session_state.page == "llm_cred_vehicle_stats":
    #st.header("LLM_CRED_VEHICLE_STATS - Vehicle Model Stats Chatbot")


    # Setup Cortex Search 
    search_service_name = "V3_VEHICLE_LLM" 
    model_name = "llama3.1-70b" 
    
    # Load Cortex Search service 
    cortex_service = ( 
        root.databases["STREAMLIT_APPS"] 
            .schemas["STREAMLIT_LLM"] 
            .cortex_search_services[search_service_name
            ] ) 

    
    # ---------------------------------------- 
    def init_messages(): 
        if "messages" not in st.session_state: 
            st.session_state.messages = [ 
                { 
                    "role": "assistant", 
                    "content": "Hi there! I can provide vehicle model insights at LB Finance. Ask me about a specific vehicle like 'Tell me about Honda Vezel 2015'." 
                } 
            ]

            
    # ---------------------------------------- 
    def detect_user_intent(user_input): 
        user_input = user_input.lower().strip() 
        
        greetings = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening"] 
        farewells = ["thank you", "thanks", "bye", "goodbye", "see you", "take care"] 
        
        if any(greet in user_input for greet in greetings): 
            return "greeting" 
        elif any(farewell in user_input for farewell in farewells): 
            return "farewell" 
        elif len(user_input.split()) <= 2: # too short to be a real vehicle query 
            return "general" 
        else: return "vehicle" 

        
    # ---------------------------------------- 
    def query_cortex_search_service(vehicle_query, limit=1): 
        results = cortex_service.search( 
            vehicle_query, 
            columns=[ "VEHICLE", 
                      "NUMBEROFFACILITIES", 
                      "TOTAL_FACILITY_AMOUNT", 
                      "AVG_FACILITY_AMOUNT", 
                      "AVG_VALUATION_AMOUNT", 
                      "RUNNING_FACILITIES",
                      "AVG_DAYS_IN_ARREARS",
                      "NON_PERFORM_COUNT", 
                      "PERFORM_COUNT", 
                      "NP_RATIO" 
                    ], 
            limit=limit 
        ).results 
        
        if not results: 
            return None 
            
        r = results[0] 
        # Safely convert numeric fields 
        try: 
            no_of_fac = int(r['NUMBEROFFACILITIES']) 
            total = float(r['TOTAL_FACILITY_AMOUNT']) 
            avg_facility = float(r['AVG_FACILITY_AMOUNT']) 
            avg_valuation = float(r['AVG_VALUATION_AMOUNT']) 
            run_fac = int(r['RUNNING_FACILITIES']) 
            avg_NDIA = float(r['AVG_DAYS_IN_ARREARS']) 
            non_perform = int(r['NON_PERFORM_COUNT']) 
            perform = int(r['PERFORM_COUNT']) 
            np_ratio = float(r['NP_RATIO']) 
        except (ValueError, TypeError, KeyError): 
            return None # Fallback in case any field is missing or malformed 
            
        return ( 
            f"Vehicle: {r['VEHICLE']}," 
            f"Number of credit facilities granted within the past two years: {no_of_fac}," 
            f"Total facility amount: Rs.{total:,.2f}," 
            f"Average facility amount: Rs.{avg_facility:,.2f}," 
            f"Average valuation amount: Rs.{avg_valuation:,.2f},"
            f"Number of running facilities: {run_fac},"  
            f"Average Number of Days in Arrears: {avg_NDIA:.2},"
            f"Number of non perform credit facilities: {non_perform}," 
            f"Number of perform credit facilities: {perform}," 
            f"NP Ratio: {np_ratio:.2%}" ) 

        
    # ---------------------------------------- 
    def classify_intent_with_llm(prompt): 
        classification_prompt = f""" Classify the user's input into one of the following categories: 
        
        - greeting: if the user is starting a conversation (e.g., "hi", "hello", "good morning") 
        - farewell: if the user is ending or thanking (e.g., "thanks", "thank you", "bye", "have a good day") 
        - vehicle_query: if the user is asking about a specific vehicle (e.g., "Tell me about Honda Fit 2015") 
        - general: if the input is unclear or unrelated 
        
        Input: "{prompt}" 
        
        Respond only with one of: greeting, farewell, vehicle_query, general. 
        """ 
        
        sql = "SELECT snowflake.cortex.complete('llama3.1-70b', ?) AS response;" 
        result = session.sql(sql, (classification_prompt,)).collect()[0]["RESPONSE"] 
        return result.strip().lower() 

        
    # ---------------------------------------- 
    def create_prompt(context, user_prompt): 
        if not context: 
            return f""" 
            The user asked: "{user_prompt}" 
            
            There is no matching vehicle data available in LB Finance records for this query.
            Please provide information about the vehicle manufacturer, typical specs, and general insights about this model, without inventing any LB Finance credit facility numbers.
            But clearly state that the specific vehicle statistics are unavailable. """ 
            
        return f""" 
        You are a helpful assistant at LB Finance specialized in vehicle loan statistics. Today is {today_str}. 
        Use the details below to respond to the user's question in a concise and human-friendly way. 
        
        Vehicle Stats: 
        {context} 
        
        User Question: 
        {user_prompt} 
        
        Guidelines: 
        - Clearly state the vehicle model and year. 
        - Mention the number of credit facilities granted by LB Finance within the past two years. 
        - Show amounts in Sri Lankan Rupees (Rs.), formatted properly. 
        - Do not mention column names or internal data terms like "frequency". 
        - If no relevant vehicle data is available, clearly inform the user. 
        """ 
        
    # ---------------------------------------- 
    def complete(prompt): 
        query = "SELECT snowflake.cortex.complete(?, ?) AS response;" 
        return session.sql(query, (model_name, prompt)).collect()[0]["RESPONSE"] 
        
    # ---------------------------------------- 
    def main():
        st.title("🏎️ Vehicle Model Insights Assistant")
        init_messages()
    
        # Display previous messages
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
    
        # Chat input
        prompt = st.chat_input("Ask a question... (e.g., Tell me about Toyota Aqua 2017)")
    
        if prompt:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
    
            intent = classify_intent_with_llm(prompt)
    
            with st.chat_message("assistant"):
                message_placeholder = st.empty()
                with st.spinner("Thinking..."):
    
                    if intent == "greeting":
                        response = "Hi there! 👋 I can help you with vehicle insights."
    
                    elif intent == "farewell":
                        response = "You're very welcome! 😊 Let me know if you have more questions anytime. Have a great day!"
    
                    elif intent == "vehicle_query":
                        # Query the database / Cortex Search
                        context = query_cortex_search_service(prompt)
                        
                        if context is None:
                            # Vehicle not found → use LLM for general vehicle info
                            final_prompt = f"""
                    You are a helpful assistant specialized in vehicles. 
                    
                    The user asked about "{prompt}", but there is no matching data in LB Finance records.
                    Do NOT invent or provide any LB Finance credit facility statistics.
                    Instead, provide:
                    
                    - Manufacturer information
                    - Typical specifications
                    - General insights about the vehicle model/year
                    
                    Respond in a concise, human-friendly manner.
                    """
                            response = complete(final_prompt)
                        else:
                            # Vehicle found → normal stats response
                            final_prompt = create_prompt(context, prompt)
                            response = complete(final_prompt)
    
    
                    else:  # general or fallback
                        response = "I'm here to help with vehicle credit statistics. Could you please provide the vehicle make and model you're interested in?"
    
                    message_placeholder.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})

    
    # ----------------------------------------
    if __name__ == "__main__":
        main()
        
    # Clear Conversation Button
    if st.button("Clear Conversation"):
        st.session_state.messages = [
            {"role": "assistant", "content": "I'm here to help with vehicle credit statistics. Could you please provide the vehicle make and model you're interested in?"}
        ]
        st.session_state.current_customer_id = None
        st.rerun()
    
    # ----------------------------------------
    
    st.button("Back to App Selection", on_click=lambda: st.session_state.update({"page": "app_selection"}))



#####################################################################################
# ---------------------------------------- LLM_CRED_ENTITY_LOOKUP chatbot page ----------------------------------------
elif st.session_state.page == "llm_cred_entity_lookup":
    #st.header("LLM_CRED_Entity Lookup Chatbot")

    # ----------------------------------------

    # Cortex Search Services config
    CORTEX_SERVICES = {
        "Supplier": {
            "name": "V5_SUPPLIER_LLM",
            "search_column": "FULLNAME" ,
            "id_field": "SUPPLIERCODE"
        },
        "Introducer": {
            "name": "V5_INTRODUCER_LLM",
            "search_column": "FULLNAME" ,
            "id_field": "INTRODUCERCODE"
        },
        "Marketing Officer": {
            "name": "V7_MARKETING_OFF_LLM",
            "search_column": "FULLNAME" ,
            "id_field": "MARKETINGOFFICEREPF"
        },
        "Business Partner": {
            "name": "V5_BSP_SUM_LLM",
            "search_column": "FULLNAME" ,
            "id_field": "MAINCLEINTBSPCODE"
        }
    }
    
    model_name = "llama3.1-70b"
    
    # ----------------------------------------
    def init_messages():
        if "messages" not in st.session_state:
            st.session_state.messages = [
                {"role": "assistant", "content": "Hi there! 👋 I'm your assistant. Choose an entity type from the sidebar and ask about a stakeholder by name (e.g., 'Kasun Perera') or by code (e.g., 'IN12345678')."}
            ]
    
        if "current_customer_id" not in st.session_state:
            st.session_state.current_customer_id = None
    
        if "current_entity_type" not in st.session_state:
            st.session_state.current_entity_type = "Supplier"
    
    # ----------------------------------------
    def classify_intent_with_llm(user_prompt):
        classification_prompt = f"""
        Classify the user's input into one of the following categories:
    
        - greeting: if the user is starting a conversation (e.g., "hi", "hello", "good morning")
        - farewell: if the user is ending or thanking (e.g., "thanks", "thank you", "bye", "have a good day")
        - entity_query: if the user is asking about a stakeholder (e.g., "Tell me about IN12345678", "Who is Kasun Perera?")
        - general: if the input is unclear or unrelated
    
        Input: "{user_prompt}"
    
        Respond only with one of: greeting, farewell, entity_query, general.
        """
    
        result = session.sql(
            "SELECT snowflake.cortex.complete(?, ?) AS response;",
            (model_name, classification_prompt)
        ).collect()[0]["RESPONSE"]
    
        return result.strip().lower()
    
    
    # ----------------------------------------
    def is_unique_identifier(identifier, entity_type):
        identifier = identifier.strip()
        if entity_type in ["Supplier", "Introducer", "Business Partner"]:
            return bool(re.match(r"^(IN|CO)\d{8}$", identifier))
        elif entity_type == "Marketing Officer":
            return bool(re.match(r"^\d{4,6}$", identifier))
        return False
    
    
    # ----------------------------------------
    def get_pronouns(entity_type, identifier=None):
        # Default neutral pronouns
        pronouns = {
            "subject": "they",
            "object": "them",
            "possessive": "their"
        }
    
        if entity_type in ["Supplier", "Introducer", "Business Partner"] and identifier:
            if identifier.startswith("CO"):  
                # Corporate account → plural
                return pronouns  
            elif identifier.startswith("IN"):  
                # Individual account → unknown gender → neutral
                return pronouns  
    
        elif entity_type == "Marketing Officer":
            # Always single person → neutral pronouns
            return pronouns
    
        return pronouns
    
    
    # ----------------------------------------
    def resolve_entity_type_by_code(identifier, session):
        identifier = identifier.strip()
    
        # Check Supplier table
        supplier_check = session.sql(f"""
            SELECT 1 FROM STREAMLIT_APPS.STREAMLIT_LLM.V4_SUPPLIER_DETAILS_LLM
            WHERE SUPPLIERCODE = '{identifier}'
            LIMIT 1
        """).collect()
        if supplier_check:
            return "Supplier"
    
        # Check Introducer table
        introducer_check = session.sql(f"""
            SELECT 1 FROM STREAMLIT_APPS.STREAMLIT_LLM.V4_INTRODUCER_DETAILS_LLM
            WHERE INTRODUCERCODE = '{identifier}'
            LIMIT 1
        """).collect()
        if introducer_check:
            return "Introducer"
    
        # Check Business Partner table
        partner_check = session.sql(f"""
            SELECT 1 FROM STREAMLIT_APPS.STREAMLIT_LLM.V4_BUSINESSPARTNER_DETAILS_LLM
            WHERE MAINCLEINTBSPCODE = '{identifier}'
            LIMIT 1
        """).collect()
        if partner_check:
            return "Business Partner"
    
        # Check Marketing Officer table
        if re.match(r"^\d{4,6}$", identifier):
            officer_check = session.sql(f"""
                SELECT 1 FROM STREAMLIT_APPS.STREAMLIT_LLM.V6_MARKETING_OFFICER_DETAILS_LLM
                WHERE MARKETINGOFFICEREPF = '{identifier}'
                LIMIT 1
            """).collect()
            if officer_check:
                return "Marketing Officer"
    
        return None
    
    
    # ----------------------------------------
    def fetch_by_code(identifier, entity_type):
        table_map = {
            "Supplier": "STREAMLIT_APPS.STREAMLIT_LLM.V4_SUPPLIER_DETAILS_LLM",
            "Introducer": "STREAMLIT_APPS.STREAMLIT_LLM.V4_INTRODUCER_DETAILS_LLM",
            "Marketing Officer": "STREAMLIT_APPS.STREAMLIT_LLM.V6_MARKETING_OFFICER_DETAILS_LLM",
            "Business Partner": "STREAMLIT_APPS.STREAMLIT_LLM.V4_BUSINESSPARTNER_DETAILS_LLM"
        }
        id_field = CORTEX_SERVICES[entity_type]["id_field"]
        query = f"SELECT * FROM {table_map[entity_type]} WHERE {id_field} = '{identifier}'"
        result = session.sql(query).to_pandas()
        return result if not result.empty else None
    
    # ----------------------------------------
    def fetch_by_name(name, entity_type):
        cortex_config = CORTEX_SERVICES[entity_type]
        cortex_service = root.databases["STREAMLIT_APPS"].schemas["STREAMLIT_LLM"].cortex_search_services[cortex_config["name"]]
    
        # Define columns per entity type
        entity_columns_map = {
            "Supplier": [
                "SUPPLIERCODE", "FULLNAME", "CITY",
                "NUMBEROFFACILITIES", "TOTAL_FACILITY_AMOUNT", "AVG_FACILITY_AMOUNT",
                "TOTAL_SUPPLIER_PAYMENT", "AVG_SUPPLIER_PAYMENT", "RUNNING_FACILITIES", "NOT_RUNNING_FACILITIES",
                "AVG_DAYS_IN_ARREARS_RUNNING", "AVG_DAYS_IN_ARREARS_NOT_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING",
                "NON_PERFORM_COUNT", "PERFORM_COUNT", "NPL_RATIO", "NPL_RATIO_NOT_RUNNING"
            ],
            "Introducer": [
                "INTRODUCERCODE", "FULLNAME", "CITY",
                "NUMBEROFFACILITIES", "TOTAL_FACILITY_AMOUNT", "AVG_FACILITY_AMOUNT",
                "TOTAL_INTRODUCER_PAYMENT", "AVG_INTRODUCER_PAYMENT", "RUNNING_FACILITIES", "NOT_RUNNING_FACILITIES",
                "AVG_DAYS_IN_ARREARS_RUNNING", "AVG_DAYS_IN_ARREARS_NOT_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING",
                "NON_PERFORM_COUNT", "PERFORM_COUNT", "NPL_RATIO", "NPL_RATIO_NOT_RUNNING"
            ],
            "Marketing Officer": [
                "MARKETINGOFFICEREPF", "FULLNAME", "BRANCH", "JOINED_DATE",
                "NUMBEROFFACILITIES", "TOTAL_FACILITY_AMOUNT", "AVG_FACILITY_AMOUNT",
                "RUNNING_FACILITIES", "NOT_RUNNING_FACILITIES", "TOTAL_FAC_AMOUNT_RUNNING", "PORTFOLIO",
                "AVG_DAYS_IN_ARREARS_RUNNING", "AVG_DAYS_IN_ARREARS_NOT_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING",
                "NPL_RATIO", "NPL_RATIO_NOT_RUNNING", "YIELD",
                "PERF_COUNT" , "SPEM_COUNT" , "SUBS_COUNT" , "DOUF_COUNT" , "LOSS_COUNT",
                "INREGION_COUNT", "OUTREGION_COUNT", "BUSINESS_CHANNEL_BROKER", "BUSINESS_CHANNEL_DIRECT",
                "BUSINESS_TYPE_REFINANCE", "BUSINESS_TYPE_NEWLY_GRANTED"
            ],
            "Business Partner": [
                "MAINCLEINTBSPCODE", "FULLNAME", "CITY", "NUMBEROFFACILITIES", 
                "TOTAL_FACILITY_AMOUNT", "AVG_FACILITY_AMOUNT", "GLN_SCORE", "PORTFOLIO", "CAPITALOUTSTANDING",
                "RUNNING_FACILITIES", "NOT_RUNNING_FACILITIES", "AVG_DAYS_IN_ARREARS_RUNNING", "AVG_DAYS_IN_ARREARS_NOT_RUNNING",
                "AVG_MAX_DAYS_IN_ARREARS_RUNNING", "AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING", 
                "NON_PERFORM_COUNT", "PERFORM_COUNT", "NPL_RATIO", "NPL_RATIO_NOT_RUNNING"
            ]
        }
    
        results = cortex_service.search(
            name,
            columns=entity_columns_map[entity_type],
            limit=1
        ).results
    
        return results[0] if results else None


    ################################safe conversion for all numeric fields
    def safe_float(value, default=0.0):
        """Safely convert a value to float, returning default if it's empty or invalid."""
        try:
            if value in (None, "", " ", "null", "NULL"):
                return default
            return float(value)
        except (ValueError, TypeError):
            return default
    
    def safe_int(value, default=0):
        """Safely convert a value to int, returning default if it's empty or invalid."""
        try:
            if value in (None, "", " ", "null", "NULL"):
                return default
            return int(value)
        except (ValueError, TypeError):
            return default

    
    # ----------------------------------------    

    def format_entity_result(data, entity_type):
        """Format entity-specific details into a human-readable explanation string."""
        if not data:
            return None
    
        explanation = []

        #####################################################################################
        # ----------- Supplier -----------
        if entity_type == "Supplier":
            explanation.append(f"Supplier Unique Identifier Code: {data.get('SUPPLIERCODE')}")
            explanation.append(f"Full Name: {data.get('FULLNAME')}")
            explanation.append(f"City: {data.get('CITY')}")
            
            explanation.append(f"Number of credit facilities granted: {safe_int(data.get('NUMBEROFFACILITIES'))}")
            explanation.append(f"Total facility amount: Rs.{safe_float(data.get('TOTAL_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Average facility amount: Rs.{safe_float(data.get('AVG_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Number of current running facilities: {safe_int(data.get('RUNNING_FACILITIES'))}")
            explanation.append(f"Number of terminated facilities: {safe_int(data.get('NOT_RUNNING_FACILITIES'))}")
            explanation.append(f"Average number of days in arrears for the running facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the running facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Number of non-performing facilities(running): {safe_int(data.get('NON_PERFORM_COUNT'))}")
            explanation.append(f"Number of performing facilities(running): {safe_int(data.get('PERFORM_COUNT'))}")
            explanation.append(f"NPL Ratio for the running facilities: {safe_float(data.get('NPL_RATIO')):.2%}")
            explanation.append(f"NPL Ratio for the terminated facilities: {safe_float(data.get('NPL_RATIO_NOT_RUNNING')):.2%}")
    
            if "TOTAL_SUPPLIER_PAYMENT" in data:
                explanation.append(f"Total supplier payment: Rs.{safe_float(data.get('TOTAL_SUPPLIER_PAYMENT')):,.2f}")
                explanation.append(f"Average supplier payment: Rs.{safe_float(data.get('AVG_SUPPLIER_PAYMENT')):,.2f}")


        #####################################################################################
        # ----------- Introducer -----------                
        elif entity_type == "Introducer":
            explanation.append(f"Introducer Unique Identifier Code: {data.get('INTRODUCERCODE')}")
            explanation.append(f"Full Name: {data.get('FULLNAME')}")
            explanation.append(f"City: {data.get('CITY')}")
    
            explanation.append(f"Number of credit facilities granted: {safe_int(data.get('NUMBEROFFACILITIES'))}")
            explanation.append(f"Total facility amount: Rs.{safe_float(data.get('TOTAL_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Average facility amount: Rs.{safe_float(data.get('AVG_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Number of current running facilities: {safe_int(data.get('RUNNING_FACILITIES'))}")
            explanation.append(f"Number of terminated facilities: {safe_int(data.get('NOT_RUNNING_FACILITIES'))}")
            explanation.append(f"Average number of days in arrears for the running facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the running facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Number of non-performing facilities(running): {safe_int(data.get('NON_PERFORM_COUNT'))}")
            explanation.append(f"Number of performing facilities(running): {safe_int(data.get('PERFORM_COUNT'))}")
            explanation.append(f"NPL Ratio for the running facilities: {safe_float(data.get('NPL_RATIO')):.2%}")
            explanation.append(f"NPL Ratio for the terminated facilities: {safe_float(data.get('NPL_RATIO_NOT_RUNNING')):.2%}")
    
            if "TOTAL_INTRODUCER_PAYMENT" in data:
                explanation.append(f"Total introducer payment: Rs.{safe_float(data.get('TOTAL_INTRODUCER_PAYMENT')):,.2f}")
                explanation.append(f"Average introducer payment: Rs.{safe_float(data.get('AVG_INTRODUCER_PAYMENT')):,.2f}")


        #####################################################################################
        # ----------- Marketing Officer -----------
        elif entity_type == "Marketing Officer":
            explanation.append(f"Marketing Officer Unique Identifier Code: {data.get('MARKETINGOFFICEREPF')}")
            explanation.append(f"Full Name: {data.get('FULLNAME')}")
            explanation.append(f"Branch: {data.get('BRANCH')}")
    
            joined_date = data.get('JOINED_DATE')
            if joined_date:
                explanation.append(f"Joined Date: {joined_date}")
    
            explanation.append(f"Number of credit facilities granted: {safe_int(data.get('NUMBEROFFACILITIES'))}")
            explanation.append(f"Total facility amount: Rs.{safe_float(data.get('TOTAL_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Average facility amount: Rs.{safe_float(data.get('AVG_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Number of current running facilities: {safe_int(data.get('RUNNING_FACILITIES'))}")
            explanation.append(f"Number of terminated facilities: {safe_int(data.get('NOT_RUNNING_FACILITIES'))}")
            explanation.append(f"Average number of days in arrears for the running facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the running facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"NPL Ratio for the running facilities: {safe_float(data.get('NPL_RATIO')):.2%}")
            explanation.append(f"NPL Ratio for the terminated facilities: {safe_float(data.get('NPL_RATIO_NOT_RUNNING')):.2%}")
    
            # Facility status breakdown
            explanation.append(
                f"Out of the running facilities, {safe_int(data.get('PERF_COUNT'))} are performing, "
                f"{safe_int(data.get('SPEM_COUNT'))} are special mention, "
                f"{safe_int(data.get('SUBS_COUNT'))} are substandard, "
                f"{safe_int(data.get('DOUF_COUNT'))} are doubtful, and "
                f"{safe_int(data.get('LOSS_COUNT'))} are loss facilities."
            )
    
            # Portfolio and performance
            explanation.append(f"Total facility amount in running facilities: Rs.{safe_float(data.get('TOTAL_FAC_AMOUNT_RUNNING')):,.2f}")
            explanation.append(f"Portfolio value: Rs.{safe_float(data.get('PORTFOLIO')):,.2f}")
            explanation.append(f"Yield: {safe_float(data.get('YIELD')):,.2f}%")
            explanation.append(
                f"In-region facilities: {safe_int(data.get('INREGION_COUNT'))}, "
                f"Out-of-region facilities: {safe_int(data.get('OUTREGION_COUNT'))}"
            )
            explanation.append(
                f"Business channel breakdown → Broker: {safe_int(data.get('BUSINESS_CHANNEL_BROKER'))}, "
                f"Direct: {safe_int(data.get('BUSINESS_CHANNEL_DIRECT'))}"
            )
            explanation.append(
                f"Business type breakdown → Refinance: {safe_int(data.get('BUSINESS_TYPE_REFINANCE'))}, "
                f"Newly Granted: {safe_int(data.get('BUSINESS_TYPE_NEWLY_GRANTED'))}"
            )


        #####################################################################################
        # ----------- Business Partner -----------        
        elif entity_type == "Business Partner":
            explanation.append(f"Business Partner Unique Identifier Code: {data.get('MAINCLEINTBSPCODE')}")
            explanation.append(f"Full Name: {data.get('FULLNAME')}")
            explanation.append(f"City: {data.get('CITY')}")
    
            explanation.append(f"Number of credit facilities granted: {safe_int(data.get('NUMBEROFFACILITIES'))}")
            explanation.append(f"Total facility amount: Rs.{safe_float(data.get('TOTAL_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Average facility amount: Rs.{safe_float(data.get('AVG_FACILITY_AMOUNT')):,.2f}")
            explanation.append(f"Number of current running facilities: {safe_int(data.get('RUNNING_FACILITIES'))}")
            explanation.append(f"Number of terminated facilities: {safe_int(data.get('NOT_RUNNING_FACILITIES'))}")
            explanation.append(f"Portfolio value: Rs.{safe_float(data.get('PORTFOLIO')):,.2f}")
            explanation.append(f"Capital Outstanding value: Rs.{safe_float(data.get('CAPITALOUTSTANDING')):,.2f}")
            explanation.append(f"Average number of days in arrears for the running facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the running facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_RUNNING')):,.2f}")
            explanation.append(f"Average maximum number of days in arrears for the terminated facilities: {safe_float(data.get('AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING')):,.2f}")
            explanation.append(f"Number of non-performing facilities(running): {safe_int(data.get('NON_PERFORM_COUNT'))}")
            explanation.append(f"Number of performing facilities(running): {safe_int(data.get('PERFORM_COUNT'))}")
            explanation.append(f"NPL Ratio for the running facilities: {safe_float(data.get('NPL_RATIO')):.2%}")
            explanation.append(f"NPL Ratio for the terminated facilities: {safe_float(data.get('NPL_RATIO_NOT_RUNNING')):.2%}")

            GLN_SCORE = data.get("GLN_SCORE")
            
            if GLN_SCORE is not None and safe_float(GLN_SCORE) > 0:
                explanation.append(
                    f"Gold Loan Customer Score: {safe_float(GLN_SCORE):,.2f}"
                )

        
        #####################################################################################
        # ----------- Unknown Entity -----------
        else:
            explanation.append(f"Entity Unique Identifier Code: {data.get('ID', 'N/A')}")
            explanation.append(f"Full Name: {data.get('FULLNAME', 'Unknown')}")
            explanation.append("No detailed metrics available for this entity type.")
    
        return ". ".join(explanation)

    
    
    # ----------------------------------------
    def create_prompt(data_text, user_prompt, entity_type, identifier=None):
        identifier_info = f"The user is referring to the stakeholder with the unique identifier: **{identifier}**.\n" if identifier else ""
        
        pronouns = get_pronouns(entity_type, identifier)
        pronoun_context = f"Use {pronouns['subject']}/{pronouns['object']}/{pronouns['possessive']} pronouns when referring to this stakeholder.\n"
    
        return f"""
        You are a helpful assistant at a financial institution. Today is {today_str}.
        
        The user is asking about a stakeholder categorized as a **{entity_type}**.
        {identifier_info}
        {pronoun_context}
        Here is the structured information retrieved from the system:
        {data_text}
        
        User's Question:
        {user_prompt}
        
        Please follow these guidelines when generating your response:
        - Start by clearly identifying the stakeholder’s **full name**.
        - If there are no matching records, simply say: f"Sorry, no matching {entity_type} found for '{identifier}'. Please try a different name or code."
        - Provide a clear, concise, and human-readable summary of the key details.
        - Use the pronouns provided above instead of repeating the stakeholder’s name too much.
        - Avoid exposing technical column names, raw data structures, or SQL-related terms.
        - Do not repeat the entire input back to the user; focus on what’s most relevant to their question.
        - Maintain a friendly, informative tone and avoid speculation.
        
        Your response:
        """
    
    
    # ----------------------------------------
    def complete(prompt):
        return session.sql("SELECT snowflake.cortex.complete(?, ?) AS response", (model_name, prompt)).collect()[0]["RESPONSE"]
    
    # ----------------------------------------
    def simulate_streaming_response(response):
        for word in response.split():
            yield word + " "
            time.sleep(0.03)
    
    # ----------------------------------------
    # UI + Logic
    st.set_page_config(page_title="🔍 Entity Lookup Chatbot")
    st.title("🔍 Entity Lookup Assistant")
    init_messages()
    
    entity_type = st.sidebar.selectbox("Choose Entity Type", list(CORTEX_SERVICES.keys()))
    st.session_state.current_entity_type = entity_type
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    
    #user_prompt = st.chat_input("Ask about an entity by name or code...")
    user_prompt = st.chat_input(f"Ask about a {entity_type} by name or code...")
    
    if user_prompt:
        st.session_state.messages.append({"role": "user", "content": user_prompt})
    
        with st.chat_message("user"):
            st.markdown(user_prompt)
    
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            
            with st.spinner("Thinking..."):
                intent = classify_intent_with_llm(user_prompt)
            
                if intent == "greeting":
                    response = f"Hello! 👋 I'm here to help you explore {entity_type} data. Please enter a {entity_type} name or code."
                elif intent == "farewell":
                    response = "You're welcome! Have a great day! 😊"
                elif intent == "general":
                    response = "I can help you look up suppliers, introducers, marketing officers, or business partners. Please provide a valid name or code."
    
                elif intent == "entity_query":
                    raw_query = user_prompt.strip().rstrip("?.")
                    identifier = raw_query if is_unique_identifier(raw_query, entity_type) else None
                
                    if identifier:
                        # Search by unique code
                        df = fetch_by_code(identifier, entity_type)
                        context = format_entity_result(df.iloc[0].dropna().to_dict(), entity_type) if df is not None else None
                        prompt = create_prompt(context, user_prompt, entity_type, identifier) if context else None
                        query_label = identifier
                    else:
                        # Search by name
                        result = fetch_by_name(raw_query, entity_type)
                        context = format_entity_result(result, entity_type) if result else None
                        prompt = create_prompt(context, user_prompt, entity_type) if context else None
                        query_label = raw_query
            
                    if not context:
                        response = f"Sorry, no matching {entity_type} found for '{query_label}'. Please try a different name or code."
                    else:
                        response = complete(prompt)
    
                    
                else:
                    response = "I'm here to help you find stakeholders. Try entering a stakeholder name or code."
            
            message_placeholder.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})


    # Clear Conversation Button
    if st.button("Clear Conversation"):
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi there! Select the entity type from the sidebar and ask about a stakeholder by name or code"}
        ]
        st.session_state.current_customer_id = None
        st.rerun()
        
    # ----------------------------------------

    
    st.button("Back to App Selection", on_click=lambda: st.session_state.update({"page": "app_selection"}))



#####################################################################################
# ---------------------------------------- LLM_Region_District_Facility chatbot page ----------------------------------------
elif st.session_state.page == "llm_region_distict":
    #st.header("LLM_CRED_Entity Lookup Chatbot")

    # #---------------------------------------------

    # Cortex Search Services
    CORTEX_SERVICES = {
        "Region": {
            "name": "V4_REGION_LLM",
            "search_column": "MAINCLIENTCITY"
        },
        "District": {
            "name": "V4_DISTRICT_LLM",
            "search_column": "MAINCLIENTDISTRICT"
        }
    }
    
    model_name = "llama3.1-70b"
    
    # ----------------------------------------
    def init_messages():
        if "messages" not in st.session_state:
            st.session_state.messages = [{
                "role": "assistant",
                "content": "Hi! I can provide facility insights by region or district. Select one from the sidebar and ask a question like 'How is Galle doing?'"
            }]
    
    
    # ----------------------------------------
    def classify_intent_with_llm(user_prompt):
        classification_prompt = f"""
        Classify the user's input into one of the following categories:
    
        - greeting: if the user is starting a conversation (e.g., "hi", "hello", "good morning")
        - farewell: if the user is ending or thanking (e.g., "thanks", "thank you", "bye", "have a good day")
        - location_query: if the user is asking about a region or district (e.g., "Tell me about Galle" or "How's Colombo?")
        - general: if the input is unclear or unrelated
    
        Input: "{user_prompt}"
    
        Respond only with one of: greeting, farewell, location_query, general.
        """
    
        result = session.sql(
            "SELECT snowflake.cortex.complete(?, ?) AS response;",
            (model_name, classification_prompt)
        ).collect()[0]["RESPONSE"]
    
        return result.strip().lower()

    

    # ----------------------------------------
    def query_cortex_search_service(query_text, service_name, search_column, limit=1):
        cortex_service = (
            root.databases["STREAMLIT_APPS"]
            .schemas["STREAMLIT_LLM"]
            .cortex_search_services[service_name]
        )
    
        results = cortex_service.search(
            query_text,
            columns=[
                search_column,
                "NUMBEROFFACILITIES",
                "TOTAL_FACILITY_AMOUNT",
                "AVG_FACILITY_AMOUNT",
                "RUNNING_FACILITIES",
                "NOT_RUNNING_FACILITIES",
                "PORTFOLIO",
                "CAPITALOUTSTANDING",
                "AVG_DAYS_IN_ARREARS_RUNNING",
                "AVG_DAYS_IN_ARREARS_NOT_RUNNING",
                "AVG_MAX_DAYS_IN_ARREARS_RUNNING",
                "AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING",
                "PERFORM_COUNT",
                "NON_PERFORM_COUNT",
                #"NON_PERFORM_COUNT_NOT_RUNNING",
                "NPL_RATIO_RUNNING",
                "NPL_RATIO_NOT_RUNNING"
            ],
            limit=limit
        ).results
    
        if not results:
            return None
    
        r = results[0]
    
        try:
            label = r[search_column]
    
            facilities = int(r["NUMBEROFFACILITIES"])
            running = int(r["RUNNING_FACILITIES"])
            not_running = int(r["NOT_RUNNING_FACILITIES"])
    
            total_amt = float(r["TOTAL_FACILITY_AMOUNT"])
            avg_amt = float(r["AVG_FACILITY_AMOUNT"])
            portfolio = float(r["PORTFOLIO"])
            capital_out = float(r["CAPITALOUTSTANDING"])
    
            avg_arrears_run = float(r["AVG_DAYS_IN_ARREARS_RUNNING"])
            avg_arrears_nr = float(r["AVG_DAYS_IN_ARREARS_NOT_RUNNING"])
    
            avg_max_arrears_run = float(r["AVG_MAX_DAYS_IN_ARREARS_RUNNING"])
            avg_max_arrears_nr = float(r["AVG_MAX_DAYS_IN_ARREARS_NOT_RUNNING"])
    
            perf_run = int(r["PERFORM_COUNT"])
            non_perf_run = int(r["NON_PERFORM_COUNT"])
            #non_perf_nr = int(r["NON_PERFORM_COUNT_NOT_RUNNING"])
    
            npl_run = float(r["NPL_RATIO_RUNNING"])
            npl_nr = float(r["NPL_RATIO_NOT_RUNNING"])
    
        except (ValueError, TypeError, KeyError):
            return None
    
        return f"""
        {label} Summary:
        - Total facilities: {facilities}
        - Running facilities: {running}, Terminated facilities: {not_running}
        - Total facility amount: Rs.{total_amt:,.2f}
        - Average facility amount: Rs.{avg_amt:,.2f}
        - Portfolio value: Rs.{portfolio:,.2f}
        - Capital outstanding: Rs.{capital_out:,.2f}
    
        Credit Quality:
        - Avg days in arrears (running): {avg_arrears_run:.1f}
        - Avg days in arrears (terminated): {avg_arrears_nr:.1f}
        - Avg max arrears (running): {avg_max_arrears_run:.1f}
        - Avg max arrears (terminated): {avg_max_arrears_nr:.1f}
    
        Performance:
        - Performing facilities (running): {perf_run}
        - Non-performing facilities (running): {non_perf_run}
        - NPL ratio (running): {npl_run:.2%}
        - NPL ratio (terminated): {npl_nr:.2%}
        """


    
    # ----------------------------------------
    def create_prompt(context, user_prompt, level):
        if not context:
            return f"""
            The user asked: "{user_prompt}"
    
            Sorry, no matching {level.lower()} data was found in LB Finance records for this query.
            Please let the user know the location was not found.
            """
        return f"""
        You are a helpful assistant at LB Finance. Today is {today_str}.
        The user asked about a {level.lower()} and you have the following data:
    
        {level} Stats:
        {context}
    
        User Question:
        {user_prompt}
    
        Guidelines:
        - State the {level.lower()} clearly (e.g., Colombo District or Galle Region)
        - Include total and average facility amounts in Sri Lankan Rupees (Rs.)
        - Mention non-performing ratio and arrears if available
        - Respond in a friendly, readable way. Avoid using technical column names
        """
    
    # ----------------------------------------
    def complete(prompt):
        return session.sql("SELECT snowflake.cortex.complete(?, ?) AS response;", (model_name, prompt)).collect()[0]["RESPONSE"]
    
    # ----------------------------------------
    def main():
        st.set_page_config(page_title="📊 Region/District Facility Insights")
        st.title("📊 Region & District Facility Insights Chatbot")
    
        init_messages()
    
        # Sidebar: Choose Region or District
        level = st.sidebar.radio("Search by:", options=["Region", "District"])
        service_info = CORTEX_SERVICES[level]
        cortex_service_name = service_info["name"]
        search_column = service_info["search_column"]
    
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
    
    
        user_prompt = st.chat_input(f"Ask about a {level.lower()}...")
    
        if user_prompt:
            st.session_state.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user"):
                st.markdown(user_prompt)
    
            with st.chat_message("assistant"):
                message_placeholder = st.empty()
                with st.spinner("Thinking..."):
                    intent = classify_intent_with_llm(user_prompt)
    
                    if intent == "greeting":
                        if level == "Region":
                            response = "Hi there! I'm here to help you with region-level facility statistics. Ask me about any city you're curious about."
                        else:  # District
                            response = "Hi there! I'm here to help you with district-level facility statistics. Ask me about any district you're curious about."
                    elif intent == "farewell":
                        response = "You're welcome! Have a great day! 😊"
                    elif intent == "location_query":
                        context = query_cortex_search_service(user_prompt, cortex_service_name, search_column)
                        prompt = create_prompt(context, user_prompt, level)
                        response = complete(prompt)
                    else:
                        response = "I'm here to help with region or district facility data. Please ask about a location like 'How is Galle performing?'"
    
                    message_placeholder.markdown(response)
    
            st.session_state.messages.append({"role": "assistant", "content": response})



    # ----------------------------------------
    if __name__ == "__main__":
        main()

        # Clear Conversation Button
    if st.button("Clear Conversation"):
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi! I can provide facility insights by region or district. Select one from the sidebar and ask a question like 'How is Galle doing?'"}
        ]
        st.session_state.current_customer_id = None
        st.rerun()
    # ----------------------------------------------

        
    st.button("Back to App Selection", on_click=lambda: st.session_state.update({"page": "app_selection"}))
