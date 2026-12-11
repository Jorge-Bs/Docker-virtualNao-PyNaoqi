FROM --platform=linux/amd64 python:2.7

# Install dependencies

ARG USER_ID=1005
ARG GROUP_ID=1006
ARG USERNAME=nao
RUN groupadd --gid $GROUP_ID $USERNAME \
	&& useradd --uid $USER_ID --gid $GROUP_ID -m $USERNAME

# python:2.7 is based on Debian buster (EOL); its repos moved to archive.debian.org
RUN echo "deb http://archive.debian.org/debian buster main contrib non-free" > /etc/apt/sources.list && \
	echo "deb http://archive.debian.org/debian-security buster/updates main contrib non-free" >> /etc/apt/sources.list && \
	apt-get update && \
	apt-get install -y \
	python-pip \
	iproute2 \
	telnet \
	iputils-ping \
	wget\
	curl\
	build-essential\
	gcc \
	cmake \
	unzip \
	libenchant1c2a \
	libavformat-dev \
	libavcodec-dev \
	libavfilter-dev \
	libswscale-dev \
	libjpeg-dev \
	libpng-dev \
	libtiff-dev \
	zlib1g-dev \
	libopenexr-dev \
	libxine2-dev \
	libeigen3-dev \
	libtbb-dev && \
	rm -rf /var/lib/apt/lists/*

RUN pip install numpy paramiko

WORKDIR /naoqi

# Copy the NAOqi for Python SDK
COPY  naoqi-amd64-2.1.4.13.tar.bz2 .
RUN  tar jxfv naoqi-amd64-2.1.4.13.tar.bz2

# Copy the NAOqi runtime boost libraries (NAOqi 2.1 is linked against boost 1.55)
COPY boost/ /naoqi/naoqi-sdk-2.1.4.13-linux64/lib/

# Set the path to the SDK and make the boost shared libraries findable
ENV LD_LIBRARY_PATH=/naoqi/naoqi-sdk-2.1.4.13-linux64/lib

EXPOSE 9559
USER nao
CMD ["/naoqi/naoqi-sdk-2.1.4.13-linux64/naoqi"]

