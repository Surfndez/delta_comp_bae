#!/bin/bash

OLD_PWD=$(pwd)
TEMPD=$(mktemp -d)

PACKAGE="bae"

echo "Generating package in folder: $TEMPD"
echo "Copy files to folder..."

# create folders
mkdir -p $TEMPD/$PACKAGE/usr/local/share/bae/

# copy app
cd $TEMPD/$PACKAGE/usr/local/share/bae/
rsync -rtuhv --exclude-from=$OLD_PWD/debian_package/rsync_ignore $OLD_PWD/ .

# copy service files
mkdir -p $TEMPD/$PACKAGE/etc/systemd/system/
cd $TEMPD/$PACKAGE/etc/systemd/system/
rsync -rtuhv $OLD_PWD/debian_package/systemd/ .

cd $OLD_PWD

# copy debian package meta data
mkdir $TEMPD/$PACKAGE/DEBIAN/
rsync -rtuhv --exclude systemd debian_package/* $TEMPD/$PACKAGE/DEBIAN/

# build the debian package
echo "Building package..."
cd $TEMPD
dpkg-deb --build $PACKAGE

# save the build package
cp -a $TEMPD/$PACKAGE.deb $OLD_PWD

# remote temporary folder structure
rm -Rf $TEMPD
echo "done!"