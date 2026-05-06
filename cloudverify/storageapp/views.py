import os
from pathlib import Path
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.contrib.auth import login
from .models import UploadedFile, AuditLog
from .forms import UploadFileForm, RegisterForm
from .utils import compute_file_hash, load_or_generate_rsa_keys, sign_hash, verify_signature

# Generate or load RSA keys persistently on disk
KEY_DIR = Path(settings.BASE_DIR) / 'rsa_keys'
PRIVATE_KEY, PUBLIC_KEY = load_or_generate_rsa_keys(KEY_DIR)

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                messages.success(request, f'Welcome {user.username}! Your account has been created.')
                return redirect('index')
            except Exception as e:
                messages.error(request, f'Error creating account: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = RegisterForm()
    return render(request, 'storageapp/register.html', {'form': form})

@login_required
def index(request):
    files = UploadedFile.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, 'storageapp/index.html', {'files': files})

@login_required
def upload_file(request):
    if request.method == 'POST':
        form = UploadFileForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                instance = form.save(commit=False)
                instance.user = request.user
                instance.filename = instance.file.name
                instance.save()

                file_path = os.path.join(settings.MEDIA_ROOT, instance.file.name)
                
                if not os.path.exists(file_path):
                    messages.error(request, 'File was uploaded but could not be found on disk.')
                    instance.delete()
                    return render(request, 'storageapp/upload.html', {'form': UploadFileForm()})

                hash_value = compute_file_hash(file_path)
                instance.filehash = hash_value
                instance.signature = sign_hash(PRIVATE_KEY, hash_value)
                instance.save()

                AuditLog.objects.create(user=request.user, action="UPLOAD", file=instance, details="File uploaded and signed.")
                messages.success(request, f'File "{instance.filename}" uploaded successfully.')
                return redirect('index')
            except Exception as e:
                messages.error(request, f'Error processing file: {str(e)}')
                return render(request, 'storageapp/upload.html', {'form': UploadFileForm()})
        else:
            messages.error(request, 'Please select a valid file.')
    else:
        form = UploadFileForm()
    return render(request, 'storageapp/upload.html', {'form': form})

@login_required
def verify_file(request, file_id):
    file = get_object_or_404(UploadedFile, id=file_id, user=request.user)
    file_path = os.path.join(settings.MEDIA_ROOT, file.file.name)

    if not os.path.exists(file_path):
        messages.error(request, 'File is missing from disk. Cannot verify integrity.')
        return redirect('index')

    recomputed_hash = compute_file_hash(file_path)
    is_intact = recomputed_hash == file.filehash
    is_signature_valid = verify_signature(PUBLIC_KEY, file.filehash, file.signature)

    AuditLog.objects.create(
        user=request.user,
        action="VERIFY",
        file=file,
        details=f"Integrity: {is_intact}, Signature: {is_signature_valid}"
    )

    return render(request, 'storageapp/verify.html', {
        'file': file,
        'recomputed_hash': recomputed_hash,
        'is_intact': is_intact,
        'is_signature_valid': is_signature_valid
    })

@login_required
def audit_log(request):
    logs = AuditLog.objects.filter(user=request.user).order_by('-timestamp')
    return render(request, 'storageapp/audit_log.html', {'logs': logs})
