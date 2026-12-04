from rest_framework import serializers
from pathlib import Path


# validating file uploading by user from frontend
class ChatUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    consent = serializers.BooleanField(required=True)

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError(
                "You must confirm that you have permission "
                "to upload and analyze this conversation."
            )

        return value

    def validate_file(self, file):
        # check extension
        if Path(file.name).suffix.lower() != ".txt":
            raise serializers.ValidationError(
                "Only whatsapp .txt exports are supported"
            )

        # check file size
        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("File must be smaller than 5MB")

        return file

    def validate(self, attrs):
        uploaded_file = attrs["file"]
        try:
            uploaded_file.seek(0)
            content = uploaded_file.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            raise serializers.ValidationError(
                {"file": "File must contain UTF-8 text."}
            )

        if not content.strip():
            raise serializers.ValidationError({"file": "File cannot be empty."})

        attrs["content"] = content
        return attrs


# validating send message
class SendMessageSerializer(serializers.Serializer):
    persona_id = serializers.IntegerField(min_value=1)

    message = serializers.CharField(
        allow_blank=False, trim_whitespace=True, max_length=4000
    )
