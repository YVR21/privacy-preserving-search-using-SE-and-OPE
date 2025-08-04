import pandas as pd
from cryptography.fernet import Fernet
from hashlib import sha256
import json
import os,time
from send2trash import send2trash

def generate_keys(password: str):
    hash_bytes = sha256(password.encode()).digest()
    scale = int.from_bytes(hash_bytes[:16], 'big') % 10000 + 1 
    salt = int.from_bytes(hash_bytes[16:], 'big') % 10000 
    fernet_key = Fernet.generate_key() 
    return (scale, salt), fernet_key

def save_keys(ope_keys, fernet_key):
    
    keys_data = {
        'ope_scale': ope_keys[0],
        'ope_salt': ope_keys[1],
        'fernet_key': fernet_key.decode() 
    }
    with open('keys.json', 'w') as key_file:
        json.dump(keys_data, key_file)

def ope_encrypt(value: int, scale: int, salt: int) -> int:
    return value * scale + salt

def ope_decrypt(value: int, scale: int, salt: int) -> int:
    return (value - salt) // scale

def fernet_encrypt(value: str, fernet: Fernet) -> str:
    return fernet.encrypt(value.encode()).decode()

def encrypt_dataset(df: pd.DataFrame, numerical_key: tuple, fernet: Fernet) -> pd.DataFrame:
    encrypted_df = pd.DataFrame()
    scale, salt = numerical_key
    for column in df.columns:
        if df[column].dtype in ['int64', 'float64']: 
            encrypted_df[column] = df[column].apply(lambda x: ope_encrypt(x, scale, salt))
        else: 
            encrypted_df[column] = df[column].apply(lambda x: fernet_encrypt(str(x), fernet))
    return encrypted_df

def delete_files_after_delay(file_paths, delay_seconds=10):
    time.sleep(delay_seconds) 
    for file_path in file_paths:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"File {file_path} has been deleted.")
        else:
            print(f"File {file_path} does not exist.")

def main():
    password = "strong_password"
    dataset_path =  "E:/WORKING_CODE_1/code/dataset3.csv"
    df = pd.read_csv(dataset_path)
    numerical_key, fernet_key = generate_keys(password)
    fernet = Fernet(fernet_key) 
    save_keys(numerical_key, fernet_key)  
    encrypted_df = encrypt_dataset(df, numerical_key, fernet)
    encrypted_df.to_csv('encrypted_dataset.csv', index=False)
    print("Encrypted dataset saved.")
    numerical_columns = df.select_dtypes(include=['number']).columns.tolist()
    print("Numerical columns available for query: ", numerical_columns)
    column_name = input("Select a numerical column for the range query: ")
    start_range = int(input("Enter the start of the range: "))
    end_range = int(input("Enter the end of the range: "))
    scale, salt = numerical_key
    start_encrypted = ope_encrypt(start_range, scale, salt)
    end_encrypted = ope_encrypt(end_range, scale, salt)
    query_mask = (encrypted_df[column_name] >= start_encrypted) & \
                 (encrypted_df[column_name] <= end_encrypted)
    range_results = encrypted_df[query_mask]
    range_results.to_csv('encrypted_range_results.csv', index=False)
    print("File encrypted_range_results.csv has been stored.")
    decrypted_results = df[query_mask]
    decrypted_results.to_csv('decrypted_range_results.csv', index=False)
    print("File decrypted_range_results.csv has been stored.")
    files_to_delete = ['decrypted_range_results.csv']
    delete_files_after_delay(files_to_delete, delay_seconds=10)

if __name__ == "__main__":
    main()