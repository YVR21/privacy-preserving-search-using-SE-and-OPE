import os
import time
import pandas as pd
import dropbox
from send2trash import send2trash
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.hmac import HMAC
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from base64 import urlsafe_b64encode, urlsafe_b64decode

def generate_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    return kdf.derive(password.encode())

def save_salt_and_key(salt: bytes, key: bytes):
    with open('salt.bin', 'wb') as f:
        f.write(salt)
    with open('encryption_key.bin', 'wb') as f:
        f.write(key)

def load_salt_and_key():
    with open('salt.bin', 'rb') as f:
        salt = f.read()
    with open('encryption_key.bin', 'rb') as f:
        key = f.read()
    return salt, key

def encrypt_data(key: bytes, data: bytes) -> bytes:
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    padder = padding.PKCS7(algorithms.AES.block_size).padder()
    padded = padder.update(data) + padder.finalize()
    encrypted = encryptor.update(padded) + encryptor.finalize()
    return urlsafe_b64encode(iv + encrypted)

def decrypt_data(key: bytes, enc: bytes) -> bytes:
    raw = urlsafe_b64decode(enc)
    iv, ciphertext = raw[:16], raw[16:]
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()
    unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
    return unpadder.update(padded) + unpadder.finalize()

def create_searchable_index(key: bytes, term: str) -> bytes:
    h = HMAC(key, hashes.SHA256(), backend=default_backend())
    h.update(term.encode())
    return h.finalize()

# ——— Dropbox integration ———

def authenticate_dropbox():
    token = os.getenv('DROPBOX_ACCESS_TOKEN')
    if not token:
        raise ValueError("Please set DROPBOX_ACCESS_TOKEN in your environment")
    return dropbox.Dropbox(token)

def file_exists_in_root(dbx, file_name: str) -> bool:
    try:
        resp = dbx.files_list_folder(path="")
        for entry in resp.entries:
            if isinstance(entry, dropbox.files.FileMetadata) and entry.name == file_name:
                return True
    except dropbox.exceptions.ApiError as e:
        print(f"Dropbox API error: {e}")
    return False

def encrypt_and_upload_to_dropbox(dataset_path: str, key: bytes, dropbox_file_name: str):
    dbx = authenticate_dropbox()
    if file_exists_in_root(dbx, dropbox_file_name):
        print(f"File '{dropbox_file_name}' already exists in your Dropbox root. Skipping upload.")
        return

    df = pd.read_csv(dataset_path)
    encrypted_df = pd.DataFrame(columns=df.columns.tolist() + ['search_index'])

    for idx, row in df.iterrows():
        enc_row = {}
        search_idxs = []
        for col in df.columns:
            term = str(row[col])
            enc_row[col] = encrypt_data(key, term.encode()).decode()
            si = create_searchable_index(key, term)
            search_idxs.append(urlsafe_b64encode(si).decode())
        enc_row['search_index'] = ';'.join(search_idxs)
        encrypted_df.loc[idx] = enc_row

    encrypted_df.to_csv('encrypted_dataset.csv', index=False)
    with open('encrypted_dataset.csv', 'rb') as f:
        dbx.files_upload(f.read(), f"/{dropbox_file_name}", mode=dropbox.files.WriteMode.add)
    print(f"Encrypted file uploaded to Dropbox as '{dropbox_file_name}'.")

def download_encrypted_dataset_from_dropbox(dropbox_file_name: str):
    dbx = authenticate_dropbox()
    try:
        md, res = dbx.files_download(path=f"/{dropbox_file_name}")
        with open('downloaded_encrypted_dataset.csv', 'wb') as f:
            f.write(res.content)
        return pd.read_csv('downloaded_encrypted_dataset.csv')
    except dropbox.exceptions.ApiError:
        print(f"File '{dropbox_file_name}' not found in your Dropbox root.")
        return None

# ——— search, decrypt, sort, cleanup (unchanged) ———

def search_encrypted_dataset(dataset, search_index):
    matches = pd.DataFrame()
    for _, row in dataset.iterrows():
        if search_index in row['search_index'].split(';'):
            matches = pd.concat([matches, pd.DataFrame([row])], ignore_index=True)
    return matches

def decrypt_search_results(matching_records, key):
    rows = []
    for _, row in matching_records.iterrows():
        dec = {}
        for col in row.index:
            if col != 'search_index':
                dec[col] = decrypt_data(key, row[col]).decode()
        rows.append(dec)
    return pd.DataFrame(rows)

def decrypt_entire_dataset(encrypted_dataset, key):
    rows = []
    for _, row in encrypted_dataset.iterrows():
        dec = {}
        for col in row.index:
            if col != 'search_index':
                dec[col] = decrypt_data(key, row[col]).decode()
        rows.append(dec)
    return pd.DataFrame(rows)

def sort_entire_dataset(decrypted_df, key):
    print(f"Available columns for sorting: {', '.join(decrypted_df.columns)}")
    col = input("Enter the column name you want to sort by: ")
    if col not in decrypted_df.columns:
        print(f"Invalid column '{col}'.")
        return None
    order = input("Enter 'asc' or 'desc': ").strip().lower()
    asc = (order == 'asc')
    # try convert to float if possible
    if decrypted_df[col].dtype == object:
        try:
            decrypted_df[col] = decrypted_df[col].astype(float)
        except ValueError:
            pass
    sorted_df = decrypted_df.sort_values(by=col, ascending=asc)

    # re‐encrypt sorted
    re_enc = pd.DataFrame()
    for c in sorted_df.columns:
        re_enc[c] = sorted_df[c].apply(lambda x: encrypt_data(key, str(x).encode()).decode())
    re_enc.to_excel('encrypted_sorted_dataset.xlsx', index=False)
    print("Encrypted sorted dataset saved.")
    sorted_df.to_excel('sorted_decrypted_dataset.xlsx', index=False)
    print("Sorted decrypted dataset saved.")
    return sorted_df

def delete_files_after_delay(file_paths, delay_seconds=10):
    time.sleep(delay_seconds)
    for fp in file_paths:
        if os.path.exists(fp):
            try:
                os.remove(fp)
                print(f"Deleted {fp}.")
            except PermissionError:
                send2trash(fp)
                print(f"Sent {fp} to Recycle Bin.")

def main():
    password = "strong_password"
    dropbox_file_name = "encrypted_dataset_.csv"
    dataset_path = "E:/WORKING_CODE_1/code/dataset3.csv"

    # generate or load
    if not (os.path.exists('salt.bin') and os.path.exists('encryption_key.bin')):
        salt = os.urandom(16)
        key = generate_key(password, salt)
        save_salt_and_key(salt, key)
    salt, key = load_salt_and_key()

    # upload & download
    encrypt_and_upload_to_dropbox(dataset_path, key, dropbox_file_name)
    enc_ds = download_encrypted_dataset_from_dropbox(dropbox_file_name)
    if enc_ds is None:
        print("Could not download encrypted dataset.")
        return

    # decrypt & search
    dec_ds = decrypt_entire_dataset(enc_ds, key)
    term = input("Enter the term to search: ")
    idx   = create_searchable_index(key, term)
    idx_e = urlsafe_b64encode(idx).decode()
    results = search_encrypted_dataset(enc_ds, idx_e)
    if results.empty:
        print(f"No records found for '{term}'.")
    else:
        results.to_excel('encrypted_search_results.xlsx', index=False)
        dec_res = decrypt_search_results(results, key)
        dec_res.to_excel('decrypted_search_results.xlsx', index=False)

    # sort
    sort_entire_dataset(dec_ds, key)

    # cleanup
    delete_files_after_delay(
        ['decrypted_search_results.xlsx', 'sorted_decrypted_dataset.xlsx'],
        delay_seconds=20
    )

if __name__ == "__main__":
    main()
